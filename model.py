import sqlite3

def create_tables():
    conn = sqlite3.connect('lab_equipment.db')
    cursor = conn.cursor()
    # Users table (usernames unique)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        userid INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        lab_tech INTEGER NOT NULL CHECK (lab_tech IN (0,1))
    )''')
    # Equipment table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS equipment (
        equipment_id TEXT PRIMARY KEY,
        equipment_name TEXT UNIQUE NOT NULL,
        quantity INTEGER NOT NULL
    )''')
    # Requests table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS requests (
        request_id INTEGER PRIMARY KEY AUTOINCREMENT,
        userid INTEGER NOT NULL,
        equipment_id TEXT NOT NULL,
        request_quantity INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT "Pending",
        comment TEXT,
        title TEXT,
        username TEXT NOT NULL,
        equipment_name TEXT NOT NULL,
        FOREIGN KEY(userid) REFERENCES users(userid),
        FOREIGN KEY(equipment_id) REFERENCES equipment(equipment_id)
    )''')
    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_tables()
    print("All tables created!")
