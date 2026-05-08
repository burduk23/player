import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'buttons.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS buttons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            action TEXT NOT NULL,
            value INTEGER
        )
    ''')
    conn.commit()
    conn.close()

def add_button(name: str, action: str, value: int = None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('INSERT INTO buttons (name, action, value) VALUES (?, ?, ?)', (name, action, value))
    conn.commit()
    conn.close()

def remove_button(button_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM buttons WHERE id = ?', (button_id,))
    conn.commit()
    conn.close()

def get_all_buttons():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, action, value FROM buttons')
    rows = cursor.fetchall()
    conn.close()
    return [{'id': row[0], 'name': row[1], 'action': row[2], 'value': row[3]} for row in rows]