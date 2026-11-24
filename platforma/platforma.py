import os
import json
import subprocess
import urllib.request

from flask import Flask, render_template, redirect, url_for, jsonify, abort

app = Flask(__name__)

KATALOG_ZADANIA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'owasp-lab')
OBRAZ = 'owasp-lab'
KONTENER = 'owasp-lab-zadanie'
PORT_ZADANIA = 5000
URL_ZADANIA = f'http://localhost:{PORT_ZADANIA}'
OPCJE_URUCHOMIENIA = [
    '-p', f'127.0.0.1:{PORT_ZADANIA}:5000',
    '--read-only',
    '--tmpfs', '/dane:mode=1777',
    '--tmpfs', '/tmp:mode=1777',
    '--security-opt', 'no-new-privileges',
    '--cap-drop', 'ALL',
    '--sysctl', 'net.ipv4.ping_group_range=0 2147483647',
    '--memory', '256m', '--cpus', '1', '--pids-limit', '256',
]

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zadania.json'), encoding='utf-8') as plik_zadan:
    ZADANIA = json.load(plik_zadan)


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


@app.route('/wyjasnienie/<kod>')
def wyjasnienie(kod):
    zadanie = next((z for z in ZADANIA if z['kod'] == kod), None)
    if not zadanie:
        abort(404)
    stan = pobierz_stan()
    rozwiazane = stan and any(z['zadanie'] == kod and z['rozwiazane'] for z in stan.get('zadania', []))
    if not rozwiazane:
        return redirect(url_for('panel'))
    return render_template('wyjasnienie.html', zadanie=zadanie)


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
        docker('run', '-d', '--name', KONTENER, *OPCJE_URUCHOMIENIA, OBRAZ)
    return redirect(url_for('panel'))


@app.route('/reset', methods=['POST'])
def reset():
    if not docker_dostepny():
        return redirect(url_for('panel'))
    docker('rm', '-f', KONTENER)
    docker('run', '-d', '--name', KONTENER, *OPCJE_URUCHOMIENIA, OBRAZ)
    return redirect(url_for('panel'))


@app.route('/zatrzymaj', methods=['POST'])
def zatrzymaj():
    if not docker_dostepny():
        return redirect(url_for('panel'))
    docker('rm', '-f', KONTENER)
    return redirect(url_for('panel'))


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8080, debug=False)
