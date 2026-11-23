import sqlite3

def polacz_baze():
    db = sqlite3.connect('/dane/baza.db')
    db.row_factory = sqlite3.Row
    return db
