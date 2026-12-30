
import sqlite3
import hashlib
import secrets
import hmac
from contextlib import contextmanager

from pathlib import Path

# ---------------- DATABASE CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "data"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "datanest.db"


# ---------------- DATABASE CONNECTION ----------------

@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ---------------- PASSWORD SECURITY ----------------

def hash_password(password):
    salt = secrets.token_bytes(16)

    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1
    )

    return f"{salt.hex()}:{password_hash.hex()}"


def verify_password(password, stored_hash):
    try:
        salt_hex, hash_hex = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=16384,
            r=8,
            p=1
        )

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, TypeError):
        return False


# ---------------- INITIALIZE DATABASE ----------------

def initialize_database():

    with get_connection() as connection:

        connection.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                theme TEXT DEFAULT 'Light',
                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                storage_path TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS report_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                report_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );
CREATE TABLE IF NOT EXISTS rag_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    successful INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_login_attempts_email_time
ON login_attempts(email, attempted_at);
        """)


# ---------------- USER REGISTRATION ----------------

def create_user(full_name, email, password):

    password_hash = hash_password(password)

    with get_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash
            )
            VALUES (?, ?, ?)
            """,
            (full_name.strip(), email.strip().lower(), password_hash)
        )

        user_id = cursor.lastrowid

        connection.execute(
            """
            INSERT INTO user_settings (user_id, theme)
            VALUES (?, 'Light')
            """,
            (user_id,)
        )

        return user_id


# ---------------- USER LOGIN ----------------

def get_user_by_email(email):

    with get_connection() as connection:

        return connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email.strip().lower(),)
        ).fetchone()


def authenticate_user(email, password):

    user = get_user_by_email(email)

    if user is None:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    return dict(user)
# ---------------- LOGIN RATE LIMITING ----------------

def record_login_attempt(email, successful):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO login_attempts (email, successful)
            VALUES (?, ?)
            """,
            (email.strip().lower(), int(successful))
        )


def is_login_rate_limited(email):
    with get_connection() as connection:
        result = connection.execute(
            """
            SELECT COUNT(*) AS attempts
            FROM login_attempts
            WHERE email = ?
              AND successful = 0
              AND attempted_at >= datetime('now', '-15 minutes')
            """,
            (email.strip().lower(),)
        ).fetchone()

    return result["attempts"] >= 5


# ---------------- PROFILE MANAGEMENT ----------------

def update_profile(user_id, full_name, email):

    with get_connection() as connection:

        connection.execute(
            """
            UPDATE users
            SET full_name = ?, email = ?
            WHERE id = ?
            """,
            (full_name.strip(), email.strip().lower(), user_id)
        )


# ---------------- SETTINGS MANAGEMENT ----------------

def get_user_theme(user_id):

    with get_connection() as connection:

        result = connection.execute(
            """
            SELECT theme
            FROM user_settings
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()

        return result["theme"] if result else "Light"


def update_user_theme(user_id, theme):

    if theme not in ["Light", "Dark"]:
        raise ValueError("Invalid theme.")

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO user_settings (user_id, theme)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET theme = excluded.theme
            """,
            (user_id, theme)
        )
