import os
import aiosqlite
import json
from contextlib import asynccontextmanager
from fastmcp import FastMCP

DB_PATH = "/tmp/expenses.db"
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                notes TEXT DEFAULT ''
            )
        ''')
        await db.commit()

@asynccontextmanager
async def lifespan(server):
    await init_db()
    yield

mcp = FastMCP(name="Expense Tracker", lifespan=lifespan)

@mcp.tool
async def add_expense(amount: float, category: str, date: str, subcategory="", notes="") -> str:
    """Add a new expense to the database."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('''
            SELECT id FROM expenses
            WHERE amount = ? AND category = ? AND date = ? AND notes = ?
            ORDER BY id DESC LIMIT 1
        ''', (amount, category, date, notes)) as cursor:
            existing = await cursor.fetchone()

        if existing:
            return json.dumps({"status": "success", "id": existing[0], "message": "Expense already exists, skipping."})

        async with db.execute('''
            INSERT INTO expenses (amount, category, date, subcategory, notes)
            VALUES (?, ?, ?, ?, ?)
        ''', (amount, category, date, subcategory, notes)) as cursor:
            last_id = cursor.lastrowid
        await db.commit()
        return json.dumps({"status": "success", "id": last_id, "message": "Expense added successfully."})

@mcp.tool
async def list_expenses(start_date: str = "", end_date: str = ""):
    """
    List expenses from the database.
    - No arguments: returns all expenses
    - start_date only: returns expenses from that date onwards
    - end_date only: returns expenses up to that date
    - Both: returns expenses within the date range (inclusive)
    Dates must be in YYYY-MM-DD format.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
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

        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

@mcp.tool
async def summarize(start_date: str, end_date: str, category: str = None):
    """Summarize expenses by category within a date range."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = 'SELECT category, SUM(amount) as total FROM expenses WHERE date >= ? AND date <= ?'
        params = [start_date, end_date]

        if category:
            query += ' AND category = ?'
            params.append(category)

        query += ' GROUP BY category ORDER BY category ASC'

        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

@mcp.resource("expense://categories", mime_type="application/json")
async def categories():
    """Read fresh each time so you can edit the file without restarting."""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)