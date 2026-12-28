
import sqlite3
from pathlib import Path


# Database location
BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(exist_ok=True)

DATABASE_PATH = LOG_DIR / "usage.db"


def get_connection():
    """Create SQLite database connection."""
    return sqlite3.connect(DATABASE_PATH)


def initialize_database():
    """Create usage table if it does not exist."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            model TEXT NOT NULL,
            prompt_tokens INTEGER NOT NULL,
            completion_tokens INTEGER NOT NULL,
            total_tokens INTEGER NOT NULL,
            cost REAL NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def save_usage(timestamp, model, prompt_tokens,
               completion_tokens, cost):
    """Save an API usage record."""

    connection = get_connection()

    cursor = connection.cursor()

    total_tokens = prompt_tokens + completion_tokens

    cursor.execute("""
        INSERT INTO usage_logs (
            timestamp,
            model,
            prompt_tokens,
            completion_tokens,
            total_tokens,
            cost
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        timestamp,
        model,
        prompt_tokens,
        completion_tokens,
        total_tokens,
        cost
    ))

    connection.commit()
    connection.close()


if __name__ == "__main__":

    initialize_database()

    print("SQLite database initialized successfully!")
    print(f"Database location: {DATABASE_PATH}")
