import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta

from database import Database


DATE_FORMAT = "%d.%m.%Y"


def parse_date(text):
    return datetime.strptime(text, DATE_FORMAT).date()


class HotelApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.title("HotelBook - бронирование номеров")
        self.geometry("1040x650")
        self.minsize(900, 580)
        self.configure(bg="#ffffff")
        self.make_style()
        self.make_widgets()
        self.search_rooms()

    def make_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=34, font=("Arial", 12))
        style.configure("Treeview.Heading", font=("Arial", 12, "bold"))
        style.configure("Blue.TButton", font=("Arial", 12, "bold"), padding=8)
        style.configure("TLabel", font=("Arial", 12))
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)

    def make_widgets(self):
        header = tk.Frame(self, bg="#244d73", height=72)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="HotelBook", bg="#244d73", fg="white",
            font=("Arial", 25, "bold")
        ).pack(side="left", padx=(24, 18))
        tk.Label(
            header, text="Подбор и бронирование номеров",
            bg="#244d73", fg="#e8eef3", font=("Arial", 13)
        ).pack(side="left", pady=(10, 0))

        filters = tk.Frame(self, bg="#eff4f8", padx=20, pady=12)
        filters.pack(fill="x")

        tomorrow = datetime.now().date() + timedelta(days=1)
        after_tomorrow = tomorrow + timedelta(days=1)
        self.date_in = tk.StringVar(value=tomorrow.strftime(DATE_FORMAT))
        self.date_out = tk.StringVar(value=after_tomorrow.strftime(DATE_FORMAT))
        self.guests = tk.IntVar(value=1)
        self.room_type = tk.StringVar(value="Все")

        self.add_filter(filters, "Заезд", ttk.Entry(filters, textvariable=self.date_in, width=13), 0)
        self.add_filter(filters, "Выезд", ttk.Entry(filters, textvariable=self.date_out, width=13), 1)
        self.add_filter(
            filters, "Гостей",
            ttk.Spinbox(filters, from_=1, to=4, textvariable=self.guests, width=7), 2
        )
        types = ttk.Combobox(
            filters, textvariable=self.room_type, state="readonly", width=13,
            values=("Все", "Стандарт", "Комфорт", "Люкс")
        )
        self.add_filter(filters, "Категория", types, 3)

        ttk.Button(
            filters, text="Найти номера", style="Blue.TButton",
            command=self.search_rooms
        ).grid(row=1, column=4, padx=(18, 0), sticky="ew")
        filters.columnconfigure(4, weight=1)

        table_frame = tk.Frame(self, bg="white", padx=20, pady=10)
        table_frame.pack(fill="both", expand=True)
        columns = ("number", "type", "capacity", "price", "description")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        self.table.heading("number", text="Номер")
        self.table.heading("type", text="Категория")
        self.table.heading("capacity", text="Мест")
        self.table.heading("price", text="Цена за сутки")
        self.table.heading("description", text="Описание")
        self.table.column("number", width=85, anchor="center")
        self.table.column("type", width=120, anchor="center")
        self.table.column("capacity", width=70, anchor="center")
        self.table.column("price", width=130, anchor="center")
        self.table.column("description", width=330)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.table.bind("<Double-1>", lambda event: self.open_booking())

        bottom = tk.Frame(self, bg="white", padx=20, pady=14)
        bottom.pack(fill="x")
        self.result_label = tk.Label(bottom, text="", bg="white", font=("Arial", 12))
        self.result_label.pack(side="left")
        ttk.Button(
            bottom, text="Забронировать", style="Blue.TButton",
            command=self.open_booking
        ).pack(side="right", padx=(10, 0))
        ttk.Button(
            bottom, text="Мои бронирования", command=self.open_my_bookings
        ).pack(side="right", padx=(10, 0))
        ttk.Button(
            bottom, text="Администратор", command=self.open_admin
        ).pack(side="right")

    def add_filter(self, parent, text, widget, column):
        tk.Label(parent, text=text, bg="#eff4f8", font=("Arial", 11)).grid(
            row=0, column=column, sticky="w", padx=(0, 10), pady=(0, 5)
        )
        widget.grid(row=1, column=column, sticky="w", padx=(0, 10))

    def get_dates(self):
        try:
            date_in = parse_date(self.date_in.get().strip())
            date_out = parse_date(self.date_out.get().strip())
        except ValueError:
            messagebox.showwarning("Проверка", "Введите даты в формате ДД.ММ.ГГГГ.")
            return None

        if date_in < datetime.now().date():
            messagebox.showwarning("Проверка", "Дата заезда не может быть в прошлом.")
            return None
        if date_out <= date_in:
            messagebox.showwarning("Проверка", "Дата выезда должна быть позже даты заезда.")
            return None
        return date_in, date_out

    def search_rooms(self):
        dates = self.get_dates()
        if dates is None:
            return
        date_in, date_out = dates
        rooms = self.db.find_rooms(
            date_in.isoformat(), date_out.isoformat(),
            int(self.guests.get()), self.room_type.get()
        )
        for item in self.table.get_children():
            self.table.delete(item)
        for room in rooms:
            self.table.insert(
                "", "end", iid=str(room["id"]),
                values=(
                    room["number"], room["type"], room["capacity"],
                    f'{room["price"]:,.0f} руб.', room["description"]
                )
            )
        self.result_label.config(text=f"Найдено свободных номеров: {len(rooms)}")

    def open_booking(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Выбор номера", "Выберите номер в таблице.")
            return
        dates = self.get_dates()
        if dates is None:
            return
        room = self.db.get_room(int(selected[0]))
        if room:
            BookingWindow(self, self.db, room, dates[0], dates[1], int(self.guests.get()))

    def open_my_bookings(self):
        MyBookingsWindow(self, self.db)

    def open_admin(self):
        password = simpledialog.askstring("Вход", "Пароль администратора:", show="*")
        if password is None:
            return
        if password != "1234":
            messagebox.showerror("Вход", "Неверный пароль.")
            return
        AdminWindow(self, self.db)


class BookingWindow(tk.Toplevel):
    def __init__(self, parent, db, room, date_in, date_out, guests):
        super().__init__(parent)
        self.parent = parent
        self.db = db
        self.room = room
        self.date_in = date_in
        self.date_out = date_out
        self.guests = guests
        self.title("Оформление бронирования")
        self.geometry("500x440")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.make_widgets()

    def make_widgets(self):
        days = (self.date_out - self.date_in).days
        self.total = float(self.room["price"]) * days

        frame = ttk.Frame(self, padding=28)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame, text=f'Номер {self.room["number"]} - {self.room["type"]}',
            font=("Arial", 20, "bold"), foreground="#244d73"
        ).pack(anchor="w", pady=(0, 12))
        ttk.Label(
            frame,
            text=(f"Заезд: {self.date_in.strftime(DATE_FORMAT)}\n"
                  f"Выезд: {self.date_out.strftime(DATE_FORMAT)}\n"
                  f"Гостей: {self.guests}\n"
                  f"Стоимость: {self.total:,.0f} руб."),
            justify="left"
        ).pack(anchor="w", pady=(0, 20))

        ttk.Label(frame, text="Фамилия и имя гостя").pack(anchor="w")
        self.guest_name = ttk.Entry(frame)
        self.guest_name.pack(fill="x", pady=(5, 14))
        ttk.Label(frame, text="Телефон").pack(anchor="w")
        self.phone = ttk.Entry(frame)
        self.phone.pack(fill="x", pady=(5, 22))

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Отмена", command=self.destroy).pack(side="right")
        ttk.Button(
            buttons, text="Подтвердить бронь", style="Blue.TButton",
            command=self.save_booking
        ).pack(side="right", padx=(0, 10))

    def save_booking(self):
        name = self.guest_name.get().strip()
        phone = self.phone.get().strip()
        if len(name) < 3:
            messagebox.showwarning("Проверка", "Введите фамилию и имя гостя.", parent=self)
            return
        digits = "".join(symbol for symbol in phone if symbol.isdigit())
        if len(digits) < 10:
            messagebox.showwarning("Проверка", "Введите корректный телефон.", parent=self)
            return

        booking_id = self.db.add_booking(
            self.room["id"], name, phone,
            self.date_in.isoformat(), self.date_out.isoformat(),
            self.guests, self.total
        )
        if booking_id is None:
            messagebox.showerror(
                "Бронирование", "Номер уже занят на выбранные даты.", parent=self
            )
            self.parent.search_rooms()
            return

        messagebox.showinfo(
            "Готово", f"Бронирование №{booking_id} создано.", parent=self
        )
        self.parent.search_rooms()
        self.destroy()


class MyBookingsWindow(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("Мои бронирования")
        self.geometry("900x500")
        self.transient(parent)
        self.make_widgets()

    def make_widgets(self):
        top = ttk.Frame(self, padding=18)
        top.pack(fill="x")
        ttk.Label(top, text="Телефон гостя").pack(side="left")
        self.phone = ttk.Entry(top, width=28)
        self.phone.pack(side="left", padx=10)
        ttk.Button(top, text="Найти", command=self.fill_table).pack(side="left")

        columns = ("id", "room", "dates", "guests", "price", "status")
        self.table = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        titles = ("№ брони", "Номер", "Период", "Гостей", "Стоимость", "Статус")
        for column, title in zip(columns, titles):
            self.table.heading(column, text=title)
        self.table.column("id", width=70, anchor="center")
        self.table.column("room", width=70, anchor="center")
        self.table.column("dates", width=220, anchor="center")
        self.table.column("guests", width=70, anchor="center")
        self.table.column("price", width=120, anchor="center")
        self.table.column("status", width=120, anchor="center")
        self.table.pack(fill="both", expand=True, padx=18)

        bottom = ttk.Frame(self, padding=18)
        bottom.pack(fill="x")
        ttk.Button(
            bottom, text="Отменить выбранную бронь", command=self.cancel_booking
        ).pack(side="right")

    def fill_table(self):
        for item in self.table.get_children():
            self.table.delete(item)
        rows = self.db.get_bookings_by_phone(self.phone.get().strip())
        for row in rows:
            date_in = datetime.fromisoformat(row["date_in"]).strftime(DATE_FORMAT)
            date_out = datetime.fromisoformat(row["date_out"]).strftime(DATE_FORMAT)
            self.table.insert(
                "", "end", iid=str(row["id"]),
                values=(row["id"], row["number"], f"{date_in} - {date_out}",
                        row["guests"], f'{row["total_price"]:,.0f} руб.', row["status"])
            )
        if not rows:
            messagebox.showinfo("Поиск", "Бронирования с таким телефоном не найдены.", parent=self)

    def cancel_booking(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Отмена", "Выберите бронирование.", parent=self)
            return
        answer = messagebox.askyesno(
            "Отмена", "Отменить выбранное бронирование?", parent=self
        )
        if answer:
            ok, text = self.db.cancel_booking(int(selected[0]))
            if ok:
                self.fill_table()
            else:
                messagebox.showwarning("Отмена", text, parent=self)


class AdminWindow(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.parent = parent
        self.db = db
        self.title("Панель администратора")
        self.geometry("980x580")
        self.transient(parent)
        self.make_widgets()
        self.fill_rooms()
        self.fill_bookings()

    def make_widgets(self):
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=12, pady=12)
        rooms_tab = ttk.Frame(tabs)
        bookings_tab = ttk.Frame(tabs)
        tabs.add(rooms_tab, text="Номерной фонд")
        tabs.add(bookings_tab, text="Все бронирования")

        room_columns = ("number", "type", "capacity", "price", "active")
        self.rooms_table = ttk.Treeview(
            rooms_tab, columns=room_columns, show="headings", selectmode="browse"
        )
        for column, title in zip(
            room_columns, ("Номер", "Категория", "Мест", "Цена", "Доступен")
        ):
            self.rooms_table.heading(column, text=title)
            self.rooms_table.column(column, anchor="center")
        self.rooms_table.pack(fill="both", expand=True, padx=12, pady=12)
        self.rooms_table.bind("<<TreeviewSelect>>", lambda event: self.show_room())

        edit = ttk.Frame(rooms_tab, padding=12)
        edit.pack(fill="x")
        ttk.Label(edit, text="Цена за сутки").pack(side="left")
        self.price = tk.StringVar()
        ttk.Entry(edit, textvariable=self.price, width=12).pack(side="left", padx=10)
        self.active = tk.BooleanVar()
        ttk.Checkbutton(edit, text="Номер доступен", variable=self.active).pack(side="left")
        ttk.Button(
            edit, text="Сохранить изменения", style="Blue.TButton", command=self.save_room
        ).pack(side="right")

        booking_columns = ("id", "guest", "phone", "room", "dates", "price", "status")
        self.bookings_table = ttk.Treeview(bookings_tab, columns=booking_columns, show="headings")
        titles = ("№", "Гость", "Телефон", "Номер", "Период", "Стоимость", "Статус")
        for column, title in zip(booking_columns, titles):
            self.bookings_table.heading(column, text=title)
        self.bookings_table.column("id", width=45, anchor="center")
        self.bookings_table.column("guest", width=150)
        self.bookings_table.column("phone", width=120)
        self.bookings_table.column("room", width=60, anchor="center")
        self.bookings_table.column("dates", width=170, anchor="center")
        self.bookings_table.column("price", width=100, anchor="center")
        self.bookings_table.column("status", width=100, anchor="center")
        self.bookings_table.pack(fill="both", expand=True, padx=12, pady=12)

    def fill_rooms(self):
        for item in self.rooms_table.get_children():
            self.rooms_table.delete(item)
        for room in self.db.get_rooms():
            self.rooms_table.insert(
                "", "end", iid=str(room["id"]),
                values=(room["number"], room["type"], room["capacity"],
                        f'{room["price"]:,.0f}', "Да" if room["is_active"] else "Нет")
            )

    def fill_bookings(self):
        for item in self.bookings_table.get_children():
            self.bookings_table.delete(item)
        for row in self.db.get_all_bookings():
            date_in = datetime.fromisoformat(row["date_in"]).strftime(DATE_FORMAT)
            date_out = datetime.fromisoformat(row["date_out"]).strftime(DATE_FORMAT)
            self.bookings_table.insert(
                "", "end", values=(
                    row["id"], row["guest_name"], row["phone"], row["number"],
                    f"{date_in} - {date_out}", f'{row["total_price"]:,.0f}', row["status"]
                )
            )

    def show_room(self):
        selected = self.rooms_table.selection()
        if not selected:
            return
        room = self.db.get_room(int(selected[0]))
        if room:
            self.price.set(str(room["price"]))
            self.active.set(bool(room["is_active"]))

    def save_room(self):
        selected = self.rooms_table.selection()
        if not selected:
            messagebox.showinfo("Номер", "Выберите номер.", parent=self)
            return
        try:
            new_price = float(self.price.get().replace(",", "."))
            if new_price <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Проверка", "Введите правильную цену.", parent=self)
            return

        self.db.update_room(int(selected[0]), new_price, self.active.get())
        self.fill_rooms()
        self.parent.search_rooms()
        messagebox.showinfo("Готово", "Изменения сохранены.", parent=self)


if __name__ == "__main__":
    app = HotelApp()
    app.mainloop()
