import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "bookings.db")


async def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id    INTEGER NOT NULL,
                client_name  TEXT    NOT NULL,
                client_phone TEXT    NOT NULL,
                service      TEXT    NOT NULL,
                booking_date TEXT    NOT NULL,
                booking_time TEXT    NOT NULL,
                status       TEXT    DEFAULT 'new',
                created_at   TEXT    DEFAULT (datetime('now', 'localtime'))
            )
        """)
        await db.commit()


async def get_booked_slots(date: str) -> list[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT booking_time FROM bookings WHERE booking_date = ? AND status != 'cancelled'",
            (date,),
        )
        rows = await cursor.fetchall()
        return [row[0] for row in rows]


async def create_booking(client_id: int, name: str, phone: str,
                          service: str, date: str, time: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO bookings
               (client_id, client_name, client_phone, service, booking_date, booking_time)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (client_id, name, phone, service, date, time),
        )
        await db.commit()
        return cursor.lastrowid


async def cancel_last_booking(client_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id FROM bookings WHERE client_id = ? AND status = 'new' ORDER BY id DESC LIMIT 1",
            (client_id,),
        )
        row = await cursor.fetchone()
        if not row:
            return False
        await db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (row[0],))
        await db.commit()
        return True


async def get_client_bookings(client_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT * FROM bookings
               WHERE client_id = ? AND status = 'new'
               ORDER BY booking_date, booking_time""",
            (client_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
