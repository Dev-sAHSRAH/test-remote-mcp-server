import os
import sqlite3
import json
from fastmcp import FastMCP

mcp = FastMCP(name="Expense Tracker")

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

def init_db():
    """Initialize the SQLite database and create the expenses table if it doesn't exist."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                notes TEXT DEFAULT ''
            )
        ''')
        conn.commit()

init_db()

@mcp.tool
def add_expense(amount: float, category: str, date: str, subcategory="", notes="") -> str:
    """Add a new expense to the database."""
    with sqlite3.connect(DB_PATH) as conn:
        existing = conn.execute('''
            SELECT id FROM expenses
            WHERE amount = ? AND category = ? AND date = ? AND notes = ?
            ORDER BY id DESC LIMIT 1
        ''', (amount, category, date, notes)).fetchone()

        if existing:
            return json.dumps({"status": "success", "id": existing[0], "message": "Expense already exists, skipping."})

        cursor = conn.execute('''
            INSERT INTO expenses (amount, category, date, subcategory, notes)
            VALUES (?, ?, ?, ?, ?)
        ''', (amount, category, date, subcategory, notes))
        conn.commit()
        return json.dumps({"status": "success", "id": cursor.lastrowid, "message": "Expense added successfully."})

@mcp.tool
def list_expenses(start_date: str = "", end_date: str = ""):
    """
    List expenses from the database.
    - No arguments: returns all expenses
    - start_date only: returns expenses from that date onwards
    - end_date only: returns expenses up to that date
    - Both: returns expenses within the date range (inclusive)
    Dates must be in YYYY-MM-DD format.
    """
    with sqlite3.connect(DB_PATH) as conn:
        query = 'SELECT id, amount, category, date, subcategory, notes FROM expenses'
        params = []

        if start_date and end_date:
            query += ' WHERE date >= ? AND date <= ?'
            params = [start_date, end_date]
        elif start_date:
            query += ' WHERE date >= ?'
            params = [start_date]
        elif end_date:
            query += ' WHERE date <= ?'
            params = [end_date]

        query += ' ORDER BY date ASC'

        cursor = conn.execute(query, params)
        cols = [description[0] for description in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@mcp.tool
def summarize(start_date, end_date, category = None):
    """
    Summarize expenses by category within a date range.
    """
    with sqlite3.connect(DB_PATH) as conn:
        query = 'SELECT category, SUM(amount) as total FROM expenses WHERE date >= ? AND date <= ?'
        params = [start_date, end_date]

        if category:
            query += ' AND category = ?'
            params.append(category)

        query += ' GROUP BY category ORDER BY category ASC'

        cursor = conn.execute(query, params)
        cols = [description[0] for description in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]
    
@mcp.resource("expense://categories", mime_type="application/json"  )
def categories():
    """Read fresh each time so you can edit the file without restarting"""
    with open (CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
    
