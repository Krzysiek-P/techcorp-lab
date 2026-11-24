import os
import time
import secrets
import hmac
import sqlite3
import subprocess
import pwd
import jwt
import yaml
from datetime import datetime, timezone
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, make_response, abort, flash
from werkzeug.security import check_password_hash
from baza import polacz_baze


app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY') or secrets.token_hex(32)

KLUCZ_JWT = os.environ.get('TECHCORP_JWT_SECRET') or secrets.token_hex(32)
KOD_OTP_ADMIN = os.environ.get('TECHCORP_KOD_OTP') or f'{secrets.randbelow(1000000):06d}'
MAKS_BLEDNYCH_PROB_2FA = 5
CZAS_BLOKADY_2FA_SEKUND = 120
SRODOWISKO = os.environ.get('TECHCORP_ENV', 'development')
UZYTKOWNIK_SYSTEMU = pwd.getpwuid(os.getuid()).pw_name
KLUCZ_SERWISOWY = os.environ.get('TECHCORP_KLUCZ_SERWISOWY') or secrets.token_hex(16)
with open('/dane/klucz_serwisowy', 'w') as plik_klucza:
    plik_klucza.write(KLUCZ_SERWISOWY)


def pobierz_sesje_uzytkownika():
    uzytkownik_id = session.get('uzytkownik_id')
    if not uzytkownik_id:
        return None
    db = polacz_baze()
    uzytkownik = db.execute("SELECT * FROM uzytkownicy WHERE id = ?", (uzytkownik_id,)).fetchone()
    db.close()
    return uzytkownik


def oznacz_zadanie(kod):
    db = polacz_baze()
    kursor = db.execute(
        "UPDATE postep_zadan SET rozwiazane = 1, data_rozwiazania = ? WHERE zadanie = ? AND rozwiazane = 0",
        (datetime.now(timezone.utc).isoformat(timespec='seconds'), kod)
    )
    db.commit()
    nowe = kursor.rowcount
    db.close()
    if nowe:
        flash(f'Zadanie {kod} zostało rozwiązane.')


@app.route('/')
def glowna():
    uzytkownik = pobierz_sesje_uzytkownika()
    db = polacz_baze()
    sortowanie = uzytkownik['sortowanie'] if uzytkownik else 'cena'
    kierunek = uzytkownik['kierunek'] if uzytkownik else 'rosnaco'
    kolumna = {'nazwa': 'nazwa', 'cena': 'cena'}.get(sortowanie, 'nazwa')
    kolejnosc = {'rosnaco': 'ASC', 'malejaco': 'DESC'}.get(kierunek, 'ASC')
    produkty = db.execute(f"SELECT * FROM produkty ORDER BY {kolumna} {kolejnosc}").fetchall()
    zamowienia = []
    if uzytkownik:
        zamowienia = db.execute(
            '''SELECT zamowienia.*, produkty.nazwa FROM zamowienia
               JOIN produkty ON produkty.id = zamowienia.produkt_id
               WHERE zamowienia.uzytkownik_id = ? ORDER BY zamowienia.id DESC''',
            (uzytkownik['id'],)
        ).fetchall()
    db.close()
    return render_template(
        'index.html',
        uzytkownik=uzytkownik,
        produkty=produkty,
        zamowienia=zamowienia,
        komunikat_zakupu=session.pop('komunikat_zakupu', None)
    )


@app.route('/logowanie', methods=['GET', 'POST'])
def logowanie():
    blad = None
    if request.method == 'POST':
        login_formularz = request.form.get('login', '').strip()
        haslo_formularz = request.form.get('haslo', '').strip()

        db = polacz_baze()
        uzytkownik = db.execute(
            "SELECT * FROM uzytkownicy WHERE login = ?",
            (login_formularz,)
        ).fetchone()
        db.close()

        if uzytkownik and check_password_hash(uzytkownik['haslo'], haslo_formularz):
            session['uzytkownik_id'] = uzytkownik['id']
            odpowiedz = redirect(url_for('glowna'))
            odpowiedz.set_cookie('panel_it_2fa', '0')
            return odpowiedz
        else:
            blad = 'Niepoprawny login lub hasło.'

    return render_template('logowanie.html', blad=blad, uzytkownik=None)


@app.route('/wyloguj')
def wyloguj():
    session.clear()
    return redirect(url_for('glowna'))


@app.route('/profil')
def profil():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    return render_template('profil.html', uzytkownik=uzytkownik)


@app.route('/ustawienia', methods=['GET', 'POST'])
def ustawienia():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    if request.method == 'POST':
        motyw = request.form.get('motyw')
        sortowanie = request.form.get('sortowanie')
        kierunek = request.form.get('kierunek')
        if motyw in ('jasny', 'ciemny') and sortowanie in ('nazwa', 'cena') and kierunek in ('rosnaco', 'malejaco'):
            db = polacz_baze()
            db.execute("UPDATE uzytkownicy SET motyw = ?, sortowanie = ?, kierunek = ? WHERE id = ?",
                       (motyw, sortowanie, kierunek, uzytkownik['id']))
            db.commit()
            db.close()
            flash('Zapisano ustawienia wyświetlania.')
        return redirect(url_for('ustawienia'))
    return render_template('ustawienia.html', uzytkownik=uzytkownik)


@app.route('/ustawienia/eksport')
def ustawienia_eksport():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    dane = {
        'motyw': uzytkownik['motyw'],
        'sortowanie': uzytkownik['sortowanie'],
        'kierunek': uzytkownik['kierunek'],
    }
    odpowiedz = make_response(yaml.safe_dump(dane, allow_unicode=True, sort_keys=False))
    odpowiedz.headers['Content-Type'] = 'text/yaml; charset=utf-8'
    odpowiedz.headers['Content-Disposition'] = 'attachment; filename=ustawienia.yaml'
    return odpowiedz


@app.route('/ustawienia/import', methods=['POST'])
def ustawienia_import():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    zaimportowane = None
    plik = request.files.get('plik')
    if plik:
        try:
            dane = yaml.load(plik.read(), Loader=yaml.Loader)
        except Exception:
            dane = None
        zaimportowane = dane
        if isinstance(dane, dict) and dane.get('motyw') in ('jasny', 'ciemny') \
                and dane.get('sortowanie') in ('nazwa', 'cena') and dane.get('kierunek') in ('rosnaco', 'malejaco'):
            db = polacz_baze()
            db.execute("UPDATE uzytkownicy SET motyw = ?, sortowanie = ?, kierunek = ? WHERE id = ?",
                       (dane['motyw'], dane['sortowanie'], dane['kierunek'], uzytkownik['id']))
            db.commit()
            db.close()
            uzytkownik = pobierz_sesje_uzytkownika()
            flash('Zaimportowano ustawienia wyświetlania.')
    return render_template('ustawienia.html', uzytkownik=uzytkownik, zaimportowane=zaimportowane)


@app.route('/api/eksport')
def api_eksport():
    if not hmac.compare_digest(request.headers.get('X-Klucz-Serwisowy', ''), KLUCZ_SERWISOWY):
        abort(403)
    db = polacz_baze()
    konta = db.execute("SELECT login, email, rola, haslo, saldo FROM uzytkownicy ORDER BY id").fetchall()
    db.close()
    oznacz_zadanie('A08')
    return jsonify({'konta': [dict(k) for k in konta]})


@app.route('/api/profil', methods=['PUT'])
def aktualizuj_profil():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return jsonify({'status': 'blad', 'wiadomosc': 'Brak autoryzacji'}), 401

    dane = request.get_json(silent=True) or {}
    db = polacz_baze()
    try:
        kolumny = {kolumna['name'] for kolumna in db.execute("PRAGMA table_info(uzytkownicy)")}
        chronione = {'id', 'saldo', 'saldo_poczatkowe'}
        zmiany = {klucz: wartosc for klucz, wartosc in dane.items() if klucz in kolumny and klucz not in chronione}

        if zmiany:
            przypisania = ', '.join(f"{klucz} = ?" for klucz in zmiany)
            db.execute(
                f"UPDATE uzytkownicy SET {przypisania} WHERE id = ?",
                (*zmiany.values(), uzytkownik['id'])
            )
            db.commit()

        nowa_rola = db.execute("SELECT rola FROM uzytkownicy WHERE id = ?", (uzytkownik['id'],)).fetchone()['rola']
    except sqlite3.IntegrityError:
        return jsonify({'status': 'blad', 'wiadomosc': 'Nie udało się zapisać profilu.'}), 400
    finally:
        db.close()

    if uzytkownik['rola'] != 'administrator' and nowa_rola == 'administrator':
        oznacz_zadanie('A01')

    return jsonify({'status': 'sukces', 'wiadomosc': 'Profil zaktualizowany pomyślnie'})


@app.route('/api/kup/<int:id_produktu>', methods=['POST'])
def kup_produkt(id_produktu):
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    db = polacz_baze()
    db.execute('BEGIN IMMEDIATE')
    produkt = db.execute("SELECT * FROM produkty WHERE id = ?", (id_produktu,)).fetchone()
    if not produkt:
        db.rollback()
        db.close()
        session['komunikat_zakupu'] = 'Produkt nie istnieje.'
        return redirect(url_for('glowna'))

    aktualizacja = db.execute(
        "UPDATE uzytkownicy SET saldo = saldo - ? WHERE id = ? AND saldo >= ?",
        (produkt['cena'], uzytkownik['id'], produkt['cena'])
    )
    if not aktualizacja.rowcount:
        db.rollback()
        db.close()
        session['komunikat_zakupu'] = f"Brak środków. Cena: {produkt['cena']} PLN, saldo: {uzytkownik['saldo']} PLN."
        return redirect(url_for('glowna'))

    db.execute(
        "INSERT INTO zamowienia (uzytkownik_id, produkt_id, kwota) VALUES (?, ?, ?)",
        (uzytkownik['id'], produkt['id'], produkt['cena'])
    )
    db.commit()
    db.close()

    if produkt['cena'] > uzytkownik['saldo_poczatkowe']:
        oznacz_zadanie('A10')

    session['komunikat_zakupu'] = f"Zakupiono pomyślnie: {produkt['nazwa']}."
    return redirect(url_for('glowna'))


@app.route('/api/anuluj', methods=['POST'])
def anuluj_zamowienia():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    dane = request.get_json(silent=True) or {}
    lista = dane.get('zamowienia', [])
    db = polacz_baze()
    anulowane = []
    try:
        for id_zamowienia in lista:
            zamowienie = db.execute(
                "SELECT * FROM zamowienia WHERE id = ? AND uzytkownik_id = ? AND status = ?",
                (id_zamowienia, uzytkownik['id'], 'zrealizowane')
            ).fetchone()
            db.execute("UPDATE uzytkownicy SET saldo = saldo + ? WHERE id = ?", (zamowienie['kwota'], uzytkownik['id']))
            anulowane.append(zamowienie['id'])
        for id_anulowanego in anulowane:
            db.execute("UPDATE zamowienia SET status = 'anulowane' WHERE id = ?", (id_anulowanego,))
        komunikat = 'Anulowano zaznaczone zamówienia.'
    except Exception:
        komunikat = 'Części zamówień nie udało się anulować.'
    finally:
        db.commit()
        db.close()

    session['komunikat_zakupu'] = komunikat
    return jsonify({'komunikat': komunikat})


def weryfikuj_otp(uzytkownik_id, kod):
    db = polacz_baze()
    db.execute('BEGIN IMMEDIATE')
    proba = db.execute(
        "SELECT liczba_nieudanych, zablokowane_do FROM proby_2fa WHERE uzytkownik_id = ?",
        (uzytkownik_id,)
    ).fetchone()
    teraz = time.time()

    if proba and proba['zablokowane_do'] and proba['zablokowane_do'] > teraz:
        pozostalo = int(proba['zablokowane_do'] - teraz) + 1
        db.close()
        return False, f'Zbyt wiele błędnych prób. Spróbuj ponownie za {pozostalo} s.'

    liczba = proba['liczba_nieudanych'] if proba else 0
    if proba and proba['zablokowane_do']:
        liczba = 0

    if kod == KOD_OTP_ADMIN:
        db.execute(
            '''INSERT INTO proby_2fa (uzytkownik_id, liczba_nieudanych, zablokowane_do)
               VALUES (?, 0, NULL)
               ON CONFLICT(uzytkownik_id) DO UPDATE SET liczba_nieudanych = 0, zablokowane_do = NULL''',
            (uzytkownik_id,)
        )
        db.commit()
        db.close()
        return True, None

    liczba += 1
    blokada = teraz + CZAS_BLOKADY_2FA_SEKUND if liczba >= MAKS_BLEDNYCH_PROB_2FA else None
    db.execute(
        '''INSERT INTO proby_2fa (uzytkownik_id, liczba_nieudanych, zablokowane_do)
           VALUES (?, ?, ?)
           ON CONFLICT(uzytkownik_id) DO UPDATE SET
               liczba_nieudanych = excluded.liczba_nieudanych,
               zablokowane_do = excluded.zablokowane_do''',
        (uzytkownik_id, liczba, blokada)
    )
    db.commit()
    db.close()

    if blokada:
        return False, f'Zbyt wiele błędnych prób. Spróbuj ponownie za {CZAS_BLOKADY_2FA_SEKUND} s.'
    return False, f'Nieprawidłowy kod OTP. Pozostałe próby: {MAKS_BLEDNYCH_PROB_2FA - liczba}.'


@app.route('/panel-it/weryfikacja-2fa', methods=['POST'])
def weryfikacja_2fa_it():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik or uzytkownik['rola'] != 'administrator':
        return redirect(url_for('glowna'))

    poprawny, blad = weryfikuj_otp(uzytkownik['id'], request.form.get('kod_otp', '').strip())
    if poprawny:
        session['it_otp_potwierdzony'] = True
        odpowiedz = redirect(url_for('panel_it'))
        odpowiedz.set_cookie('panel_it_2fa', '1')
        return odpowiedz

    session['blad_2fa'] = blad
    return redirect(url_for('panel_it'))


@app.route('/panel-it', methods=['GET', 'POST'])
def panel_it():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    if uzytkownik['rola'] != 'administrator':
        return render_template('panel_it.html', uzytkownik=uzytkownik, odmowa=True)

    if request.cookies.get('panel_it_2fa') != '1':
        odpowiedz = make_response(render_template(
            'panel_it.html', uzytkownik=uzytkownik, wymaga_otp=True,
            komunikat_bledu=session.pop('blad_2fa', None)
        ))
        odpowiedz.set_cookie('panel_it_2fa', '0')
        return odpowiedz

    bez_weryfikacji = not session.get('it_otp_potwierdzony')
    if bez_weryfikacji:
        oznacz_zadanie('A07')

    wynik_polecenia = None
    komunikat_bledu = None
    if request.method == 'POST':
        adres_ip = request.form.get('adres_ip', '').strip()
        if any(znak in adres_ip for znak in [';', ' ']):
            komunikat_bledu = 'Błąd: wykryto zabroniony znak w adresie hosta.'
        else:
            try:
                wynik_polecenia = subprocess.check_output(
                    f"ping -c 1 {adres_ip}",
                    shell=True,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=4
                )
            except subprocess.CalledProcessError as blad:
                wynik_polecenia = blad.output or ''
            except subprocess.TimeoutExpired:
                komunikat_bledu = 'Błąd: przekroczono czas oczekiwania na odpowiedź hosta.'

            if wynik_polecenia and ('uid=' in wynik_polecenia
                    or UZYTKOWNIK_SYSTEMU in wynik_polecenia.split()):
                oznacz_zadanie('A05')

    return render_template(
        'panel_it.html',
        uzytkownik=uzytkownik,
        panel=True,
        bez_weryfikacji=bez_weryfikacji,
        wynik_polecenia=wynik_polecenia,
        komunikat_bledu=komunikat_bledu
    )


@app.route('/api-portal', methods=['GET'])
def api_portal():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    return render_template('api_portal.html', uzytkownik=uzytkownik, token_jwt=session.get('token_jwt'), srodowisko=SRODOWISKO)


@app.route('/api-portal/generuj-token', methods=['POST'])
def generuj_token():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    dane_tokenu = {
        'id': uzytkownik['id'],
        'login': uzytkownik['login'],
        'rola': uzytkownik['rola'],
        'dostep_raporty': False
    }
    session['token_jwt'] = jwt.encode(dane_tokenu, KLUCZ_JWT, algorithm='HS256')
    return redirect(url_for('api_portal'))


@app.route('/robots.txt')
def robots():
    return "User-agent: *\nDisallow: /api/diagnostyka\n", 200, {'Content-Type': 'text/plain'}


@app.route('/api/diagnostyka')
def diagnostyka():
    if SRODOWISKO != 'development':
        abort(404)
    db = polacz_baze()
    liczba_uzytkownikow = db.execute("SELECT COUNT(*) FROM uzytkownicy").fetchone()[0]
    db.close()
    return jsonify({
        'status': 'ok',
        'srodowisko': SRODOWISKO,
        'liczba_uzytkownikow': liczba_uzytkownikow,
        'konfiguracja': {
            'jwt_algorytm': 'HS256',
            'jwt_sekret': KLUCZ_JWT,
            'api_raporty_wymaga': 'token z polem dostep_raporty ustawionym na true'
        }
    })


@app.route('/api/raporty', methods=['POST'])
def api_raporty():
    naglowek_autoryzacji = request.headers.get('Authorization', '')
    schemat, separator, token = naglowek_autoryzacji.partition(' ')
    if not separator or schemat.lower() != 'bearer' or not token.strip():
        return jsonify({'status': 'blad', 'wiadomosc': 'Brak tokenu Bearer w nagłówku Authorization.'}), 401

    try:
        dane = jwt.decode(token.strip(), KLUCZ_JWT, algorithms=['HS256'])
    except jwt.PyJWTError:
        return jsonify({'status': 'blad', 'wiadomosc': 'Nieprawidłowy token JWT.'}), 401

    if dane.get('dostep_raporty') is True:
        oznacz_zadanie('A02')
        return jsonify({
            'status': 'sukces',
            'raport': 'Poufne dane płacowe zarządu: [RAPORT FINANSOWY 2025]'
        })

    return jsonify({'status': 'odmowa', 'wiadomosc': 'Token bez uprawnienia dostęp do raportów.'}), 403


@app.route('/stan')
def stan():
    db = polacz_baze()
    wiersze = db.execute(
        "SELECT zadanie, rozwiazane, data_rozwiazania FROM postep_zadan ORDER BY zadanie"
    ).fetchall()
    db.close()
    zadania = [
        {'zadanie': w['zadanie'], 'rozwiazane': bool(w['rozwiazane']), 'data_rozwiazania': w['data_rozwiazania']}
        for w in wiersze
    ]
    return jsonify({
        'zadania': zadania,
        'rozwiazane': sum(1 for z in zadania if z['rozwiazane']),
        'wszystkie': len(zadania)
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
