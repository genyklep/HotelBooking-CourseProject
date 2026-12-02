import os
import tempfile
import unittest
from datetime import date, timedelta

try:
    from database import Database
except ModuleNotFoundError:
    from HotelBooking.database import Database


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        file.close()
        self.db_file = file.name
        self.db = Database(self.db_file)

    def tearDown(self):
        os.remove(self.db_file)

    def test_start_rooms_created(self):
        self.assertEqual(len(self.db.get_rooms()), 8)

    def test_booking_hides_room_for_same_dates(self):
        room = self.db.get_rooms()[0]
        date_in = (date.today() + timedelta(days=5)).isoformat()
        date_out = (date.today() + timedelta(days=7)).isoformat()
        booking_id = self.db.add_booking(
            room["id"], "Иванов Иван", "+7 900 111-22-33",
            date_in, date_out, 1, 5000
        )
        self.assertIsNotNone(booking_id)
        self.assertFalse(self.db.room_is_free(room["id"], date_in, date_out))

    def test_cancel_makes_room_free(self):
        room = self.db.get_rooms()[0]
        date_in = (date.today() + timedelta(days=5)).isoformat()
        date_out = (date.today() + timedelta(days=7)).isoformat()
        booking_id = self.db.add_booking(
            room["id"], "Петров Петр", "+7 900 444-55-66",
            date_in, date_out, 1, 5000
        )
        ok, _ = self.db.cancel_booking(booking_id)
        self.assertTrue(ok)
        self.assertTrue(self.db.room_is_free(room["id"], date_in, date_out))

    def test_room_filter(self):
        date_in = (date.today() + timedelta(days=10)).isoformat()
        date_out = (date.today() + timedelta(days=11)).isoformat()
        rooms = self.db.find_rooms(date_in, date_out, 3, "Комфорт")
        self.assertEqual(len(rooms), 1)
        self.assertEqual(rooms[0]["number"], "202")


if __name__ == "__main__":
    unittest.main()
