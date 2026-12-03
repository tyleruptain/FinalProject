"""Data tier: all SQLite access lives here.

Every query uses ? placeholders (parameterized queries), which protects
the app from SQL injection.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "campflow.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows behave like dictionaries
    return conn


def query(sql, params=()):
    """Run a SELECT and return all rows."""
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def execute(sql, params=()):
    """Run an INSERT/UPDATE and save the change."""
    conn = get_connection()
    try:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def init_db():
    """Create the tables if they don't exist yet."""
    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS campers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                guardian_email TEXT NOT NULL,
                fee REAL NOT NULL,
                paid INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                location TEXT NOT NULL,
                is_outdoor INTEGER NOT NULL DEFAULT 0,
                weather_note TEXT
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                date TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        conn.commit()
    finally:
        conn.close()


# ---- Campers ----
def get_campers():
    return query("SELECT * FROM campers ORDER BY name")


def add_camper(name, age, guardian_email, fee):
    return execute(
        "INSERT INTO campers (name, age, guardian_email, fee) VALUES (?, ?, ?, ?)",
        (name, age, guardian_email, fee),
    )


def mark_camper_paid(camper_id):
    execute("UPDATE campers SET paid = 1 WHERE id = ?", (camper_id,))


# ---- Activities ----
def get_activities():
    return query("SELECT * FROM activities ORDER BY date, start_time")


def add_activity(name, date, start_time, end_time, location, is_outdoor):
    return execute(
        """INSERT INTO activities
           (name, date, start_time, end_time, location, is_outdoor)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (name, date, start_time, end_time, location, is_outdoor),
    )

def get_activity(activity_id):
    rows = query("SELECT * FROM activities WHERE id = ?", (activity_id,))
    return rows[0] if rows else None


def update_weather_note(activity_id, note):
    execute("UPDATE activities SET weather_note = ? WHERE id = ?", (note, activity_id))
    
# ---- Expenses ----
def get_expenses():
    return query("SELECT * FROM expenses ORDER BY date DESC")


def add_expense(description, category, amount, date):
    return execute(
        "INSERT INTO expenses (description, category, amount, date) VALUES (?, ?, ?, ?)",
        (description, category, amount, date),
    )

# ---- Settings ----
def get_setting(key, default=None):
    rows = query("SELECT value FROM settings WHERE key = ?", (key,))
    return rows[0]["value"] if rows else default


def set_setting(key, value):
    execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))


def clear_weather_notes():
    """Forecasts belong to a place, so they're cleared when the location changes."""
    execute("UPDATE activities SET weather_note = NULL")