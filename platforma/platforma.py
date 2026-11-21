import os
import json
import subprocess
import urllib.request

from flask import Flask, render_template, redirect, url_for, jsonify

app = Flask(__name__)

KATALOG_ZADANIA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'owasp-lab')
OBRAZ = 'owasp-lab'
KONTENER = 'owasp-lab-zadanie'
PORT_ZADANIA = 5000
URL_ZADANIA = f'http://localhost:{PORT_ZADANIA}'

ZADANIA = [
    {
        'kod': 'A01', 'nazwa': 'Broken Access Control', 'cwe': 'CWE-863',
        'cel': 'Zdobądź uprawnienia administratora, zaczynając od konta zwykłego pracownika. Zwróć uwagę, jak formularz profilu zapisuje dane.',
        'podpowiedzi': [
            'Profil zapisujesz żądaniem PUT /api/profil - podejrzyj w DevTools → Network, co dokładnie wysyła formularz.',
            'Serwer aktualizuje wszystkie pola z JSON-a pasujące do kolumn tabeli użytkownika, nie tylko e-mail i opis.',
            'Dołóż do wysyłanego JSON-a pole "rola": "administrator", wyślij ponownie, a potem wejdź w „Panel administracyjny”.'
        ],
        'mit_lokalizacja': 'Formularz profilu pozwala zmienić e-mail i opis, ale serwer przyjmuje i zapisuje wszystkie przesłane pola - w tym rolę użytkownika. Dzięki temu zwykły pracownik może sam nadać sobie uprawnienia administratora.',
        'mit_naprawa': 'Serwer powinien zapisywać tylko te pola, które użytkownik ma prawo zmieniać (e-mail, opis), a resztę ignorować. O przyznaniu roli czy uprawnień nigdy nie mogą decydować dane przysłane z przeglądarki.'
    },
    {
        'kod': 'A02', 'nazwa': 'Security Misconfiguration', 'cwe': 'CWE-489',
        'cel': 'Pobierz poufny raport finansowy z „Portalu API”, choć token wygenerowany przez aplikację nie daje do niego dostępu.',
        'podpowiedzi': [
            'Wygeneruj token w Portalu API i zdekoduj go (np. jwt.io) - zobacz pole "dostep_raporty": false.',
            'Aby podpisać własny token z innym polem, potrzebujesz sekretu. Sprawdź plik robots.txt.',
            '/api/diagnostyka ujawnia sekret JWT. Podpisz nim token z "dostep_raporty": true i wyślij do /api/raporty.'
        ],
        'mit_lokalizacja': 'W aplikacji pozostał techniczny adres diagnostyczny, który w odpowiedzi ujawnia tajny klucz do podpisywania tokenów. Znając ten klucz, można wystawić sobie token z dowolnymi uprawnieniami.',
        'mit_naprawa': 'Funkcje diagnostyczne i tryb debugowania należy wyłączać poza środowiskiem deweloperskim, a tajnych kluczy nigdy nie pokazywać w odpowiedziach aplikacji. Sekrety trzyma się w konfiguracji serwera, z dala od użytkownika.'
    },
    {
        'kod': 'A05', 'nazwa': 'Injection', 'cwe': 'CWE-78',
        'cel': 'Ustal, z uprawnieniami jakiego użytkownika systemu działa aplikacja, korzystając z konsoli diagnostycznej w Panelu IT (najpierw potrzebny dostęp admina i przejście 2FA).',
        'podpowiedzi': [
            'Konsola uruchamia polecenie ping do podanego hosta. Filtr blokuje tylko znak ; oraz spację.',
            'Użyj operatora powłoki bez spacji (np. |), aby dopisać własne polecenie do ping.',
            'Wpisz 127.0.0.1|id - w wyniku pojawi się uid=... potwierdzające wykonanie dowolnego polecenia.'
        ],
        'mit_lokalizacja': 'Konsola diagnostyczna wstawia wpisany adres hosta wprost do polecenia systemowego. Odpowiednio spreparowany wpis pozwala dołączyć i wykonać na serwerze własne polecenie.',
        'mit_naprawa': 'Dane od użytkownika nie powinny trafiać bezpośrednio do poleceń systemowych. Adres trzeba ściśle sprawdzić (czy to poprawny adres IP), a polecenie uruchamiać tak, by jego argumenty nie mogły zostać potraktowane jako osobne komendy. Samo blokowanie wybranych znaków nie wystarcza.'
    },
    {
        'kod': 'A07', 'nazwa': 'Authentication Failures', 'cwe': 'CWE-302',
        'cel': 'Dostań się do konsoli Panelu IT, mimo że nie masz aplikacji generującej kody 2FA (dysponujesz jedynie kontem administratora).',
        'podpowiedzi': [
            'Panel IT wymaga kodu 2FA. Po wejściu zajrzyj do ciasteczek (DevTools → Application → Cookies).',
            'Jest tam ciasteczko panel_it_2fa z wartością 0 - to znacznik stanu weryfikacji po stronie przeglądarki.',
            'Zmień wartość z 0 na 1 i odśwież stronę - serwer ufa ciasteczku zamiast stanowi sesji.'
        ],
        'mit_lokalizacja': 'O tym, czy użytkownik przeszedł weryfikację dwuetapową, decyduje zwykłe ciasteczko w przeglądarce. Użytkownik może je sam zmienić i „udać”, że podał kod, choć tego nie zrobił.',
        'mit_naprawa': 'Informację o przejściu 2FA serwer musi przechowywać u siebie (w sesji), a nie w danych, które użytkownik może dowolnie edytować. Przeglądarka nie może sama potwierdzać, że uwierzytelnienie się powiodło.'
    },
    {
        'kod': 'A10', 'nazwa': 'Mishandling of Exceptional Conditions', 'cwe': 'CWE-460',
        'cel': 'Kup „Bilet na konferencję IT” (500 PLN), mając na starcie tylko 100 PLN na koncie.',
        'podpowiedzi': [
            'Kup tani produkt, a potem w „Moje zamówienia” anuluj je - środki wracają. Podejrzyj w Network żądanie POST /api/anuluj.',
            'Anulowanie dopisuje środki w pętli, a status zmienia dopiero po pętli. Dołóż do listy nieistniejące id jako „truciznę”.',
            'Wyślij {"zamowienia":[prawdziwe_id, ..., 999999]} - środki wrócą, ale status zostanie „zrealizowane”, więc można powtarzać aż do 500 PLN.'
        ],
        'mit_lokalizacja': 'Przy zbiorczym anulowaniu zamówień aplikacja najpierw zwraca środki, a dopiero potem oznacza zamówienia jako anulowane. Jeśli po drodze wystąpi błąd, zwrot zostaje zapisany, ale zamówienie nadal wygląda na aktywne - można je anulować ponownie i mnożyć pieniądze.',
        'mit_naprawa': 'Taka operacja powinna być niepodzielna: albo wykona się w całości, albo zostanie cofnięta. Gdy w trakcie pojawi się błąd, wszystkie dotychczasowe zmiany (w tym zwrot środków) trzeba wycofać, zamiast zapisywać stan połowiczny.'
    },
]


def docker(*argumenty):
    return subprocess.run(['docker', *argumenty], capture_output=True, text=True)


def docker_dostepny():
    try:
        return docker('info').returncode == 0
    except FileNotFoundError:
        return False


def obraz_istnieje():
    return docker('images', '-q', OBRAZ).stdout.strip() != ''


def czy_dziala():
    wynik = docker('ps', '--filter', f'name=^{KONTENER}$', '--format', '{{.Names}}')
    return wynik.stdout.strip() == KONTENER


def pobierz_stan():
    try:
        with urllib.request.urlopen(f'{URL_ZADANIA}/stan', timeout=1) as odpowiedz:
            return json.loads(odpowiedz.read())
    except Exception:
        return None


@app.route('/')
def panel():
    dostepny = docker_dostepny()
    return render_template(
        'panel.html',
        zadania=ZADANIA,
        docker_ok=dostepny,
        dziala=dostepny and czy_dziala(),
        obraz=dostepny and obraz_istnieje(),
        url_zadania=URL_ZADANIA
    )


@app.route('/api/stan')
def api_stan():
    dostepny = docker_dostepny()
    dziala = dostepny and czy_dziala()
    return jsonify({'docker_ok': dostepny, 'dziala': dziala, 'stan': pobierz_stan() if dziala else None})


@app.route('/uruchom', methods=['POST'])
def uruchom():
    if not docker_dostepny():
        return redirect(url_for('panel'))
    if not obraz_istnieje():
        docker('build', '-t', OBRAZ, KATALOG_ZADANIA)
    if not czy_dziala():
        docker('rm', '-f', KONTENER)
        docker('run', '-d', '--name', KONTENER, '-p', f'127.0.0.1:{PORT_ZADANIA}:5000', OBRAZ)
    return redirect(url_for('panel'))


@app.route('/reset', methods=['POST'])
def reset():
    if not docker_dostepny():
        return redirect(url_for('panel'))
    docker('rm', '-f', KONTENER)
    docker('run', '-d', '--name', KONTENER, '-p', f'127.0.0.1:{PORT_ZADANIA}:5000', OBRAZ)
    return redirect(url_for('panel'))


@app.route('/zatrzymaj', methods=['POST'])
def zatrzymaj():
    if not docker_dostepny():
        return redirect(url_for('panel'))
    docker('rm', '-f', KONTENER)
    return redirect(url_for('panel'))


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8080, debug=False)
