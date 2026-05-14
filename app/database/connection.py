import sqlite3

DATABASE_NAME = "despesas.db"

def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    return conn