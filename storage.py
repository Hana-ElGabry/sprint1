import sqlite3
from datetime import datetime, timezone
from config import DB_PATH
from models import ExpenseItem


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                technician TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                description TEXT NOT NULL,
                vendor TEXT,
                expense_date TEXT,
                raw_message TEXT
            )
            """
        )
        conn.commit()


def save_expenses(
    technician: str,
    items: list[ExpenseItem],
    raw_message: str,
) -> int:
    """Saves only items that have a confirmed numeric amount."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    valid_items = [item for item in items if item.amount is not None]
    if not valid_items:
        return 0

    with sqlite3.connect(DB_PATH) as conn:
        conn.executemany(
            """
            INSERT INTO expenses (
                created_at, technician, category, amount,
                currency, description, vendor, expense_date, raw_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    now,
                    technician,
                    item.category,
                    item.amount,
                    item.currency,
                    item.description,
                    item.vendor,
                    item.expense_date,
                    raw_message,
                )
                for item in valid_items
            ],
        )
        conn.commit()
    return len(valid_items)


def load_expenses() -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM expenses ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]