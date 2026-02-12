import sqlite3
from config import Config

def get_db():
    conn = sqlite3.connect(Config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        matricule TEXT UNIQUE,
        name TEXT,
        password TEXT,
        role TEXT
    )
    """)
        # إنشاء أدمن افتراضي إذا لم يكن موجود
conn = get_db()
admin = conn.execute("SELECT * FROM users WHERE matricule='admin'").fetchone()
if not admin:
    from werkzeug.security import generate_password_hash
    conn.execute(
        "INSERT INTO users (matricule,name,password,role) VALUES (?,?,?,?)",
        ("admin", "Administrator", generate_password_hash("Admin@123"), "admin")
    )


    conn.execute("""
    CREATE TABLE IF NOT EXISTS bulletins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        matricule TEXT,
        filename TEXT,
        month TEXT,
        UNIQUE(matricule, month)
    )
    """)

conn.commit()
conn.close()
