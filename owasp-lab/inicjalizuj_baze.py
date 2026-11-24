import sqlite3
from werkzeug.security import generate_password_hash


def stworz_baze():
    db = sqlite3.connect('/dane/baza.db')
    kursor = db.cursor()

    for tabela in ['uzytkownicy', 'produkty', 'zamowienia', 'proby_2fa', 'postep_zadan']:
        kursor.execute(f'DROP TABLE IF EXISTS {tabela}')

    kursor.execute('''
        CREATE TABLE uzytkownicy (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            haslo TEXT NOT NULL,
            email TEXT NOT NULL,
            rola TEXT NOT NULL DEFAULT 'uzytkownik',
            opis TEXT NOT NULL DEFAULT '',
            saldo REAL NOT NULL DEFAULT 50,
            saldo_poczatkowe REAL NOT NULL DEFAULT 50,
            motyw TEXT NOT NULL DEFAULT 'jasny',
            sortowanie TEXT NOT NULL DEFAULT 'cena',
            kierunek TEXT NOT NULL DEFAULT 'rosnaco'
        )
    ''')

    kursor.execute('''
        CREATE TABLE produkty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nazwa TEXT NOT NULL,
            cena REAL NOT NULL,
            opis TEXT NOT NULL
        )
    ''')

    kursor.execute('''
        CREATE TABLE zamowienia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uzytkownik_id INTEGER NOT NULL,
            produkt_id INTEGER NOT NULL,
            kwota REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'zrealizowane',
            data_zamowienia TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    kursor.execute('''
        CREATE TABLE proby_2fa (
            uzytkownik_id INTEGER PRIMARY KEY,
            liczba_nieudanych INTEGER NOT NULL DEFAULT 0,
            zablokowane_do REAL
        )
    ''')

    kursor.execute('''
        CREATE TABLE postep_zadan (
            zadanie TEXT PRIMARY KEY,
            rozwiazane INTEGER NOT NULL DEFAULT 0,
            data_rozwiazania TEXT
        )
    ''')

    kursor.execute(
        'INSERT INTO uzytkownicy (login, haslo, email, rola, opis, saldo, saldo_poczatkowe) VALUES (?, ?, ?, ?, ?, ?, ?)',
        ('student', generate_password_hash('student123'), 'student@firma.local',
         'uzytkownik', 'Inżynier oprogramowania', 100.0, 100.0)
    )
    kursor.execute(
        'INSERT INTO uzytkownicy (login, haslo, email, rola, opis, saldo, saldo_poczatkowe) VALUES (?, ?, ?, ?, ?, ?, ?)',
        ('administrator', generate_password_hash('0VY8(f@dVpTX'), 'admin@firma.local',
         'administrator', 'Administrator główny', 9999.0, 9999.0)
    )

    pracownicy = [
        ('a.nowak', 'pracownik', 'Specjalista ds. sprzedaży', 60.0),
        ('p.wisniewski', 'pracownik', 'Programista', 150.0),
        ('k.wojcik', 'kierownik', 'Kierownik projektu', 300.0),
        ('m.kowalczyk', 'pracownik', 'Analityk danych', 90.0),
        ('t.kaminski', 'pracownik', 'Tester oprogramowania', 75.0),
        ('e.lewandowska', 'kierownik', 'Kierownik działu HR', 420.0),
        ('r.zielinski', 'pracownik', 'Administrator systemów', 110.0),
        ('b.szymanski', 'pracownik', 'Konsultant IT', 95.0),
        ('j.wozniak', 'pracownik', 'Grafik', 55.0),
        ('d.dabrowski', 'administrator', 'Administrator infrastruktury', 800.0),
        ('l.kozlowski', 'pracownik', 'Programista', 130.0),
        ('a.jankowski', 'pracownik', 'Specjalista ds. wsparcia', 70.0),
        ('s.mazur', 'kierownik', 'Kierownik sprzedaży', 350.0),
        ('w.kwiatkowski', 'pracownik', 'Inżynier DevOps', 160.0),
        ('g.krawczyk', 'pracownik', 'Analityk bezpieczeństwa', 140.0),
        ('h.piotrowski', 'pracownik', 'Programista', 120.0),
        ('n.grabowska', 'pracownik', 'Projektant UX', 85.0),
        ('o.nowakowski', 'pracownik', 'Specjalista ds. marketingu', 65.0),
        ('i.pawlowski', 'pracownik', 'Administrator baz danych', 145.0),
        ('u.michalska', 'kierownik', 'Kierownik IT', 500.0),
        ('c.adamczyk', 'pracownik', 'Help desk', 50.0),
        ('f.dudek', 'administrator', 'Administrator sieci', 700.0),
    ]
    for login, rola, stanowisko, saldo in pracownicy:
        kursor.execute(
            'INSERT INTO uzytkownicy (login, haslo, email, rola, opis, saldo, saldo_poczatkowe) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (login, generate_password_hash('Firmowe2025!'), f'{login}@techcorp.local', rola, stanowisko, saldo, saldo)
        )

    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Kubek firmowy', 30.0, 'Ceramiczny kubek termiczny z logo firmy')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Koszulka techniczna', 45.0, 'Bawełniana koszulka pracownicza')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Bilet na konferencję IT', 500.0, 'Przepustka na coroczną konferencję branżową')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Plecak na laptopa', 120.0, 'Wodoodporny plecak z przegrodą na laptopa 15 cali')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Słuchawki biurowe', 89.0, 'Słuchawki nauszne z redukcją szumu otoczenia')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Notes firmowy', 15.0, 'Notatnik A5 w twardej oprawie z logo firmy')")

    for zadanie in ['A01', 'A02', 'A05', 'A07', 'A08', 'A10']:
        kursor.execute('INSERT INTO postep_zadan (zadanie, rozwiazane) VALUES (?, 0)', (zadanie,))

    db.commit()
    db.close()


if __name__ == '__main__':
    stworz_baze()
