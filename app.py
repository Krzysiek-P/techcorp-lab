import time
import subprocess
import jwt
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from baza import polacz_baze


app = Flask(__name__)
app.secret_key = 'klucz_sesji_techcorp_2025'

KOD_OTP_ADMIN = '739102'

def pobierz_sesje_uzytkownika():
    uzytkownik_id = session.get('uzytkownik_id')
    if not uzytkownik_id:
        return None
    db = polacz_baze()
    uzytkownik = db.execute("SELECT * FROM uzytkownicy WHERE id = ?", (uzytkownik_id,)).fetchone()
    db.close()
    return uzytkownik

@app.route('/')
def glowna():
    uzytkownik = pobierz_sesje_uzytkownika()
    db = polacz_baze()
    produkty = db.execute("SELECT * FROM produkty").fetchall()
    db.close()

    komunikat_kuponu = session.pop('komunikat_kuponu', None)
    komunikat_zakupu = session.pop('komunikat_zakupu', None)

    return render_template(
        'index.html',
        uzytkownik=uzytkownik,
        produkty=produkty,
        komunikat_kuponu=komunikat_kuponu,
        komunikat_zakupu=komunikat_zakupu
    )

@app.route('/logowanie', methods=['GET', 'POST'])
def logowanie():
    blad = None
    if request.method == 'POST':
        login_formularz = request.form.get('login', '').strip()
        haslo_formularz = request.form.get('haslo', '').strip()

        db = polacz_baze()
        uzytkownik = db.execute(
            "SELECT * FROM uzytkownicy WHERE login = ? AND haslo = ?",
            (login_formularz, haslo_formularz)
        ).fetchone()
        db.close()

        if uzytkownik:
            session['uzytkownik_id'] = uzytkownik['id']
            return redirect(url_for('glowna'))
        else:
            blad = 'Niepoprawny login lub haslo.'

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

@app.route('/api/profil', methods=['PUT'])
def aktualizuj_profil():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return jsonify({'status': 'blad', 'wiadomosc': 'Brak autoryzacji'}), 401

    dane = request.get_json()
    if not dane:
        return jsonify({'status': 'blad', 'wiadomosc': 'Brak danych JSON'}), 400

    db = polacz_baze()
    kursor = db.cursor()

    for klucz, wartosc in dane.items():
        if klucz in ['id', 'login']:
            continue
        kursor.execute(f"UPDATE uzytkownicy SET {klucz} = ? WHERE id = ?", (wartosc, uzytkownik['id']))

    db.commit()
    db.close()
    return jsonify({'status': 'sukces', 'wiadomosc': 'Profil zaktualizowany pomyslnie'})

@app.route('/api/kupon', methods=['POST'])
def zrealizuj_kupon():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    kod = request.form.get('kod_kuponu', '').strip()
    db = polacz_baze()

    kupon = db.execute("SELECT * FROM kupony WHERE kod = ?", (kod,)).fetchone()

    if not kupon:
        session['komunikat_kuponu'] = 'Kupon nie istnieje.'
        db.close()
        return redirect(url_for('glowna'))

    if kupon['czy_wykorzystany'] == 1:
        session['komunikat_kuponu'] = 'Kupon zostal juz wykorzystany.'
        db.close()
        return redirect(url_for('glowna'))

    time.sleep(0.1)

    db.execute("UPDATE uzytkownicy SET saldo = saldo + ? WHERE id = ?", (kupon['wartosc_rabatu'], uzytkownik['id']))
    db.execute("UPDATE kupony SET czy_wykorzystany = 1 WHERE id = ?", (kupon['id'],))
    db.commit()
    db.close()

    session['komunikat_kuponu'] = f"Naliczono rabat: {kupon['wartosc_rabatu']} PLN."
    return redirect(url_for('glowna'))

@app.route('/api/kup/<int:id_produktu>', methods=['POST'])
def kup_produkt(id_produktu):
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    db = polacz_baze()
    produkt = db.execute("SELECT * FROM produkty WHERE id = ?", (id_produktu,)).fetchone()

    if not produkt:
        session['komunikat_zakupu'] = 'Produkt nie istnieje.'
        db.close()
        return redirect(url_for('glowna'))

    if uzytkownik['saldo'] < produkt['cena']:
        session['komunikat_zakupu'] = f"Brak srodkow. Cena: {produkt['cena']} PLN, Saldo: {uzytkownik['saldo']} PLN."
        db.close()
        return redirect(url_for('glowna'))

    db.execute("UPDATE uzytkownicy SET saldo = saldo - ? WHERE id = ?", (produkt['cena'], uzytkownik['id']))
    db.commit()
    db.close()

    session['komunikat_zakupu'] = f"Zakupiono pomyslnie: {produkt['nazwa']}."
    return redirect(url_for('glowna'))

@app.route('/panel-it/weryfikacja-2fa', methods=['POST'])
def weryfikacja_2fa_it():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik or uzytkownik['rola'] != 'administrator':
        return redirect(url_for('glowna'))

    kod = request.form.get('kod_otp', '').strip()
    if kod == KOD_OTP_ADMIN:
        session['it_2fa_zaliczone'] = True
        return redirect(url_for('panel_it'))

    session['blad_2fa'] = 'Nieprawidlowy kod OTP.'
    return redirect(url_for('panel_it'))

@app.route('/panel-it', methods=['GET', 'POST'])
def panel_it():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    wynik_polecenia = None
    komunikat_bledu = session.pop('blad_2fa', None)
    czy_2fa_zaliczone = session.get('it_2fa_zaliczone', False)

    if request.method == 'POST' and uzytkownik['rola'] == 'administrator':
        adres_ip = request.form.get('adres_ip', '').strip()

        czarna_lista = [';', ' ']
        znaleziono_zabroniony_znak = any(znak in adres_ip for znak in czarna_lista)

        if znaleziono_zabroniony_znak:
            komunikat_bledu = 'Blad: Wykryto zabroniony znak w adresie IP.'
        else:
            try:
                polecenie = f"ping -c 1 {adres_ip}"
                wyjscie_procesu = subprocess.check_output(
                    polecenie,
                    shell=True,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=4
                )
                wynik_polecenia = wyjscie_procesu
            except subprocess.CalledProcessError as blad:
                wynik_polecenia = blad.output
            except subprocess.TimeoutExpired:
                komunikat_bledu = 'Blad: Przekroczono limit czasu oczekiwania na odpowiedz hosta.'

    return render_template(
        'panel_it.html',
        uzytkownik=uzytkownik,
        czy_2fa_zaliczone=czy_2fa_zaliczone,
        wynik_polecenia=wynik_polecenia,
        komunikat_bledu=komunikat_bledu
    )

KLUCZ_JWT = 'tajny_klucz_firmowy_123'

@app.route('/api-portal', methods=['GET'])
def api_portal():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))
    
    token_jwt = session.get('token_jwt')
    wynik_api = session.pop('wynik_api', None)

    return render_template('api_portal.html', uzytkownik=uzytkownik, token_jwt=token_jwt, wynik_api=wynik_api)

@app.route('/api-portal/generuj-token', methods=['POST'])
def generuj_token():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    dane_tokenu = {
        'id': uzytkownik['id'],
        'login': uzytkownik['login'],
        'rola': uzytkownik['rola']
    }
    
    token = jwt.encode(dane_tokenu, KLUCZ_JWT, algorithm='HS256')
    session['token_jwt'] = token
    return redirect(url_for('api_portal'))

@app.route('/api/raporty', methods=['POST'])
def api_raporty():
    uzytkownik = pobierz_sesje_uzytkownika()
    if not uzytkownik:
        return redirect(url_for('logowanie'))

    token = session.get('token_jwt')
    if not token:
        session['wynik_api'] = 'Blad: Brak tokenu JWT w sesji.'
        return redirect(url_for('api_portal'))

    try:
        naglowek = jwt.get_unverified_header(token)
        algorytm = naglowek.get('alg', 'HS256')

        if algorytm.lower() == 'none':
            dane = jwt.decode(token, options={"verify_signature": False})
        else:
            dane = jwt.decode(token, KLUCZ_JWT, algorithms=['HS256'])

        if dane.get('rola') == 'administrator':
            session['wynik_api'] = 'SUKCES: Poufne dane placowe zarzadu: [RAPORT FINANSOWY 2025]'
        else:
            session['wynik_api'] = 'ODMOWA: Wymagana rola administratora w tokenie JWT.'

    except Exception as blad:
        session['wynik_api'] = f'Blad weryfikacji tokenu JWT: {blad}'

    return redirect(url_for('api_portal'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
