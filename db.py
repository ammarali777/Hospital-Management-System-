import sqlite3
import os
import hashlib

BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, 'hospital.db')


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def _hash(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()


def verify_user(username: str, password: str) -> bool:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT password_hash, password_salt FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return False
    stored_hash, salt = row
    return stored_hash == _hash(password, salt)


def create_user(username: str, password: str, role_id: int = 2, full_name: str = None, email: str = None):
    conn = get_conn()
    cur = conn.cursor()
    salt = os.urandom(8).hex()
    h = _hash(password, salt)
    cur.execute(
        "INSERT INTO users (username, password_hash, password_salt, role_id, full_name, email) VALUES (?, ?, ?, ?, ?, ?)",
        (username, h, salt, role_id, full_name, email)
    )
    conn.commit()
    conn.close()


# simple query helper

def fetch_df(sql: str, params: tuple = ()):  # returns a list of rows
    import pandas as pd
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def get_roles():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM roles ORDER BY id")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_role_id(name: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM roles WHERE name = ?", (name,))
    r = cur.fetchone()
    conn.close()
    return r[0] if r else None


def get_user(username: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT u.id, u.username, u.full_name, r.name as role_name FROM users u LEFT JOIN roles r ON u.role_id = r.id WHERE u.username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "full_name": row[2], "role": row[3]}


def change_password(username: str, old_password: str, new_password: str):
    if not verify_user(username, old_password):
        return False, "Current password is incorrect"
    conn = get_conn()
    cur = conn.cursor()
    salt = os.urandom(8).hex()
    h = _hash(new_password, salt)
    cur.execute("UPDATE users SET password_hash = ?, password_salt = ? WHERE username = ?", (h, salt, username))
    conn.commit()
    conn.close()
    return True, "Password changed"
