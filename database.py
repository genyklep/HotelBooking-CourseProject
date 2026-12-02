import os
import sqlite3
from datetime import date


class Database:
    def __init__(self, db_file=None):
        if db_file is None:
            folder = os.path.join(os.path.dirname(__file__), "data")
            os.makedirs(folder, exist_ok=True)
            db_file = os.path.join(folder, "hotel.db")
        self.db_file = db_file
        self.create_tables()
        self.add_start_rooms()

    def connect(self):
        connection = sqlite3.connect(self.db_file)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def create_tables(self):
        with self.connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    number TEXT NOT NULL UNIQUE,
                    type TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    description TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id INTEGER NOT NULL,
                    guest_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    date_in TEXT NOT NULL,
                    date_out TEXT NOT NULL,
                    guests INTEGER NOT NULL,
                    total_price REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Подтверждено',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (room_id) REFERENCES rooms(id)
                )
            """)

    def add_start_rooms(self):
        rooms = [
            ("101", "Стандарт", 1, 2500, "Одноместный номер"),
            ("102", "Стандарт", 2, 3200, "Двуспальная кровать"),
            ("103", "Стандарт", 2, 3200, "Две отдельные кровати"),
            ("201", "Комфорт", 2, 4300, "Номер с рабочей зоной"),
            ("202", "Комфорт", 3, 5100, "Номер с дополнительным местом"),
            ("203", "Комфорт", 2, 4500, "Номер с балконом"),
            ("301", "Люкс", 2, 7000, "Спальня и гостиная"),
            ("302", "Люкс", 4, 9000, "Семейный двухкомнатный номер")
        ]
        with self.connect() as connection:
            count = connection.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
            if count == 0:
                connection.executemany("""
                    INSERT INTO rooms (number, type, capacity, price, description)
                    VALUES (?, ?, ?, ?, ?)
                """, rooms)

    def find_rooms(self, date_in, date_out, guests, room_type="Все"):
        sql = """
            SELECT * FROM rooms r
            WHERE r.is_active = 1
              AND r.capacity >= ?
              AND (? = 'Все' OR r.type = ?)
              AND NOT EXISTS (
                  SELECT 1 FROM bookings b
                  WHERE b.room_id = r.id
                    AND b.status != 'Отменено'
                    AND ? < b.date_out
                    AND ? > b.date_in
              )
            ORDER BY r.price, r.number
        """
        with self.connect() as connection:
            return connection.execute(
                sql, (guests, room_type, room_type, date_in, date_out)
            ).fetchall()

    def get_room(self, room_id):
        with self.connect() as connection:
            return connection.execute(
                "SELECT * FROM rooms WHERE id = ?", (room_id,)
            ).fetchone()

    def get_rooms(self):
        with self.connect() as connection:
            return connection.execute("SELECT * FROM rooms ORDER BY number").fetchall()

    def room_is_free(self, room_id, date_in, date_out):
        with self.connect() as connection:
            count = connection.execute("""
                SELECT COUNT(*) FROM bookings
                WHERE room_id = ? AND status != 'Отменено'
                  AND ? < date_out AND ? > date_in
            """, (room_id, date_in, date_out)).fetchone()[0]
            return count == 0

    def add_booking(self, room_id, guest_name, phone, date_in, date_out, guests, total_price):
        if not self.room_is_free(room_id, date_in, date_out):
            return None
        with self.connect() as connection:
            cursor = connection.execute("""
                INSERT INTO bookings
                    (room_id, guest_name, phone, date_in, date_out, guests, total_price)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (room_id, guest_name, phone, date_in, date_out, guests, total_price))
            return cursor.lastrowid

    def get_bookings_by_phone(self, phone):
        clear_phone = "".join(symbol for symbol in phone if symbol.isdigit())
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT b.*, r.number
                FROM bookings b
                JOIN rooms r ON r.id = b.room_id
                ORDER BY b.created_at DESC, b.id DESC
            """).fetchall()
            return [
                row for row in rows
                if "".join(symbol for symbol in row["phone"] if symbol.isdigit()) == clear_phone
            ]

    def get_all_bookings(self):
        with self.connect() as connection:
            return connection.execute("""
                SELECT b.*, r.number
                FROM bookings b
                JOIN rooms r ON r.id = b.room_id
                ORDER BY b.created_at DESC, b.id DESC
            """).fetchall()

    def cancel_booking(self, booking_id):
        with self.connect() as connection:
            booking = connection.execute(
                "SELECT * FROM bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            if booking is None:
                return False, "Бронирование не найдено."
            if booking["status"] == "Отменено":
                return False, "Бронирование уже отменено."
            if booking["date_in"] <= date.today().isoformat():
                return False, "Нельзя отменить начавшееся бронирование."
            connection.execute(
                "UPDATE bookings SET status = 'Отменено' WHERE id = ?", (booking_id,)
            )
            return True, "Бронирование отменено."

    def update_room(self, room_id, price, is_active):
        with self.connect() as connection:
            connection.execute("""
                UPDATE rooms SET price = ?, is_active = ? WHERE id = ?
            """, (price, 1 if is_active else 0, room_id))
