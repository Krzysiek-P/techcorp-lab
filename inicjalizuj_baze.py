import sqlite3

def stworz_baze():
    db = sqlite3.connect('baza.db')
    kursor = db.cursor()

    kursor.execute('DROP TABLE IF EXISTS uzytkownicy')
    kursor.execute('''
        CREATE TABLE uzytkownicy (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            haslo TEXT NOT NULL,
            email TEXT NOT NULL,
            rola TEXT DEFAULT 'uzytkownik',
            opis TEXT DEFAULT '',
            saldo REAL DEFAULT 50.0
        )
    ''')

    kursor.execute('DROP TABLE IF EXISTS produkty')
    kursor.execute('''
        CREATE TABLE produkty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nazwa TEXT NOT NULL,
            cena REAL NOT NULL,
            opis TEXT NOT NULL
        )
    ''')

    kursor.execute('DROP TABLE IF EXISTS kupony')
    kursor.execute('''
        CREATE TABLE kupony (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kod TEXT UNIQUE NOT NULL,
            wartosc_rabatu REAL NOT NULL,
            czy_wykorzystany INTEGER DEFAULT 0
        )
    ''')

    kursor.execute('''
        INSERT INTO uzytkownicy (login, haslo, email, rola, opis, saldo)
        VALUES ('student', 'student123', 'student@firma.local', 'uzytkownik', 'Inzynier oprogramowania', 50.0)
    ''')

    kursor.execute('''
        INSERT INTO uzytkownicy (login, haslo, email, rola, opis, saldo)
        VALUES ('administrator', 'BardzoTajneHaslo2025!', 'admin@firma.local', 'administrator', 'Administrator glowny', 9999.0)
    ''')

    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Kubek firmowy', 30.0, 'Ceramiczny kubek termiczny z logo firmy')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Koszulka techniczna', 45.0, 'Bawelniana koszulka pracownicza')")
    kursor.execute("INSERT INTO produkty (nazwa, cena, opis) VALUES ('Bilet na konferencje IT', 500.0, 'Przepustka na doroczna konferencje branzowa')")

    kursor.execute("INSERT INTO kupony (kod, wartosc_rabatu, czy_wykorzystany) VALUES ('RABAT50', 50.0, 0)")

    db.commit()
    db.close()

if __name__ == '__main__':
    stworz_baze()
