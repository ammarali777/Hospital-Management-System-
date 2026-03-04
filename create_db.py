import sqlite3
import os
import hashlib

BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, 'hospital.db')
SCHEMA_FILE = os.path.join(BASE, 'schema.sql')


def init_db(db_path: str = DB_PATH):
    """Create database tables and seed default roles and admin user."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Run schema
    with open(SCHEMA_FILE, 'r', encoding='utf-8') as f:
        sql = f.read()
    conn.executescript(sql)
    conn.commit()

    # Seed roles (admin, receptionist, doctor)
    cur.execute("INSERT OR IGNORE INTO roles (id, name, description) VALUES (?, ?, ?)", (1, 'admin', 'Administrator'))
    cur.execute("INSERT OR IGNORE INTO roles (id, name, description) VALUES (?, ?, ?)", (2, 'receptionist', 'Receptionist / Front Desk'))
    cur.execute("INSERT OR IGNORE INTO roles (id, name, description) VALUES (?, ?, ?)", (3, 'doctor', 'Doctor / Clinician'))
    conn.commit()

    # Create default admin user if not exists (username: admin, password: admin)
    cur.execute("SELECT id FROM users WHERE username = ?", ('admin',))
    if cur.fetchone() is None:
        salt = os.urandom(8).hex()
        password = 'admin'
        password_hash = hashlib.sha256((salt + password).encode()).hexdigest()
        cur.execute(
            "INSERT INTO users (username, password_hash, password_salt, role_id, full_name, email) VALUES (?, ?, ?, ?, ?, ?)",
            ('admin', password_hash, salt, 1, 'Administrator', 'admin@example.com')
        )
        conn.commit()

    conn.close()
    return True


if __name__ == '__main__':
    print('Initializing database...')
    init_db()
    print('Done. Default admin user: username=admin, password=admin')