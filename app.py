import csv
import sys
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.append(str(Path(__file__).resolve().parent / "Services"))

from database.data import Database
from appointment import AppointmentService
from models import ValidationError

db = Database()
service = AppointmentService(db)

TEAL = "#0f766e"
STATUS_COLORS = {"booked": "#fde68a", "done": "#bbf7d0", "cancelled": "#fecaca"}
SLOTS_PER_ROW = 6


class FormError(Exception):
    """A missing or wrong value in the form."""


def doctors():
    return [(f"Dr. {name} ({specialty})", i) for i, name, specialty, *_ in db.all("SELECT * FROM Doctors")]


def patients():
    return [(f"{name} - {phone}", i) for i, name, phone, _ in db.all("SELECT * FROM Patients")]


def require(*values):
    if any(v is None or v == "" for v in values):
        raise FormError("Please fill all fields")


def to_int(text, label):
    try:
        return int(text)
    except ValueError:
        raise FormError(f"{label} must be a number")


class Picker(ttk.Combobox):
    """A read-only list that shows labels and returns the selected ID."""

    def __init__(self, parent, items):
        super().__init__(parent, state="readonly", width=30)
        self.set_items(items)

    def set_items(self, items):
        self.ids = [i for _, i in items]
        self["values"] = [label for label, _ in items]

    def selected_id(self):
        index = self.current()
        return self.ids[index] if index >= 0 else None


def field(parent, column, label, widget):
    ttk.Label(parent, text=label).grid(row=0, column=column, sticky="w", padx=5)
    widget.grid(row=1, column=column, sticky="ew", padx=5)
    parent.columnconfigure(column, weight=1)
    return widget


def make_table(parent, columns, height=6):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    for column in columns:
        tree.heading(column, text=column)
        tree.column(column, width=120, anchor="w")
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return frame, tree


def fill_table(tree, rows):
    tree.delete(*tree.get_children())
    for row in rows:
        tree.insert("", "end", values=list(row))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MediSlot")
        self.geometry("960x700")
        self.minsize(800, 600)
        self.setup_style()

        header = tk.Frame(self, bg=TEAL, padx=28, pady=16)
        header.pack(fill="x", padx=12, pady=12)
        tk.Label(header, text="MediSlot", bg=TEAL, fg="white",
                 font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(header, text="Clinic Appointment Scheduler", bg=TEAL, fg="white",
                 font=("Segoe UI", 11)).pack(anchor="w")

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.book_tab = self.build_book_tab()
        self.build_schedule_tab()
        self.build_patients_tab()
        self.tabs.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", padding=7)
        style.configure("Primary.TButton", background=TEAL, foreground="white")
        style.map("Primary.TButton", background=[("active", "#14b8a6")])
        style.configure("Danger.TButton", background="#dc2626", foreground="white")
        style.map("Danger.TButton", background=[("active", "#ef4444")])
        style.configure("Treeview", rowheight=28)

    def report_callback_exception(self, kind, error, trace):
        """Tkinter calls this for any error in a button or event: show it as a popup."""
        if isinstance(error, (ValidationError, FormError)):
            messagebox.showerror("Error", str(error), parent=self)
        else:
            super().report_callback_exception(kind, error, trace)
            messagebox.showerror("Unexpected error", str(error), parent=self)

    # ---------------- Book tab ----------------
    def build_book_tab(self):
        tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(tab, text="Book")

        form = ttk.Frame(tab)
        form.pack(fill="x")
        self.doctor = field(form, 0, "Doctor", Picker(form, doctors()))
        self.patient = field(form, 1, "Patient", Picker(form, patients()))
        self.day = tk.StringVar(value=str(date.today() + timedelta(days=1)))
        day_entry = field(form, 2, "Date (YYYY-MM-DD)", ttk.Entry(form, textvariable=self.day))

        self.slots_frame = ttk.LabelFrame(tab, text="Free times (choose a doctor first)", padding=10)
        self.slots_frame.pack(fill="both", expand=True, pady=12)
        for column in range(SLOTS_PER_ROW):
            self.slots_frame.columnconfigure(column, weight=1)
        self.time = tk.StringVar()

        buttons = ttk.Frame(tab)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Refresh times", command=self.show_slots).pack(
            side="left", fill="x", expand=True, padx=5)
        ttk.Button(buttons, text="Confirm booking", style="Primary.TButton", command=self.book).pack(
            side="left", fill="x", expand=True, padx=5)

        self.doctor.bind("<<ComboboxSelected>>", lambda e: self.show_slots())
        day_entry.bind("<Return>", lambda e: self.show_slots())
        # Old times are cleared when the date is edited, so they can't be booked by mistake
        self.day.trace_add("write", lambda *a: self.clear_slots())
        return tab

    def clear_slots(self):
        self.time.set("")
        for widget in self.slots_frame.winfo_children():
            widget.destroy()

    def show_slots(self):
        self.clear_slots()
        doctor_id, day = self.doctor.selected_id(), self.day.get().strip()
        if doctor_id is None or not day:
            return
        slots = service.free_slots(doctor_id, day)
        if not slots:
            ttk.Label(self.slots_frame, text="No free slots on this date, try another day").grid(
                row=0, column=0, columnspan=SLOTS_PER_ROW)
        for index, slot in enumerate(slots):
            tk.Radiobutton(
                self.slots_frame, text=slot, value=slot, variable=self.time,
                indicatoron=False, selectcolor="#99f6e4", padx=10, pady=8,
            ).grid(row=index // SLOTS_PER_ROW, column=index % SLOTS_PER_ROW,
                   sticky="ew", padx=4, pady=4)

    def book(self):
        doctor_id, patient_id = self.doctor.selected_id(), self.patient.selected_id()
        day, time = self.day.get().strip(), self.time.get()
        require(doctor_id, patient_id, day, time)
        number = service.book(doctor_id, patient_id, f"{day} {time}")
        messagebox.showinfo("MediSlot", f"Booked, appointment ID: {number}", parent=self)
        self.show_slots()

    def on_tab_changed(self, event):
        if self.tabs.select() == str(self.book_tab):
            self.show_slots()

    # ---------------- Schedule tab ----------------
    def build_schedule_tab(self):
        tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(tab, text="Schedule")

        form = ttk.Frame(tab)
        form.pack(fill="x")
        self.s_doctor = field(form, 0, "Doctor", Picker(form, doctors()))
        self.s_day = field(form, 1, "Date (YYYY-MM-DD)", ttk.Entry(form))
        self.s_day.insert(0, str(date.today() + timedelta(days=1)))

        ttk.Button(tab, text="Show schedule", style="Primary.TButton",
                   command=self.show_schedule).pack(fill="x", padx=5, pady=10)

        cards = ttk.Frame(tab)
        cards.pack(fill="x")
        self.cards = {}
        for column, label in enumerate(["Booked", "Done", "Cancelled", "Free"]):
            card = ttk.Frame(cards, relief="solid", borderwidth=1, padding=8)
            card.grid(row=0, column=column, sticky="ew", padx=5)
            cards.columnconfigure(column, weight=1)
            self.cards[label] = ttk.Label(card, text="-", font=("Segoe UI", 18, "bold"))
            self.cards[label].pack()
            ttk.Label(card, text=label).pack()

        # Bottom widgets are packed first so the table can't push them off the window
        actions = ttk.Frame(tab)
        actions.pack(side="bottom", fill="x")
        actions.columnconfigure((1, 3), weight=1)
        ttk.Label(actions, text="Appointment ID").grid(row=0, column=0, sticky="w", padx=5)
        self.number = ttk.Entry(actions, width=10)
        self.number.grid(row=0, column=1, sticky="ew", padx=5, pady=4)
        ttk.Button(actions, text="Cancel appointment", style="Danger.TButton",
                   command=self.cancel).grid(row=0, column=4, sticky="ew", padx=5)
        ttk.Label(actions, text="Diagnosis").grid(row=1, column=0, sticky="w", padx=5)
        self.diagnosis = ttk.Entry(actions)
        self.diagnosis.grid(row=1, column=1, columnspan=3, sticky="ew", padx=5, pady=4)
        ttk.Button(actions, text="Add visit note", command=self.finish).grid(
            row=1, column=4, sticky="ew", padx=5)

        ttk.Button(tab, text="Export CSV", command=self.export_csv).pack(
            side="bottom", fill="x", padx=5, pady=8)

        frame, self.table = make_table(tab, ["ID", "Time", "Patient", "Status"], height=5)
        frame.pack(fill="both", expand=True, padx=5, pady=(10, 0))
        for status, color in STATUS_COLORS.items():
            self.table.tag_configure(status, background=color)
        self.table.bind("<<TreeviewSelect>>", self.pick_appointment)

    def schedule_inputs(self):
        doctor_id, day = self.s_doctor.selected_id(), self.s_day.get().strip()
        require(doctor_id, day)
        return doctor_id, day

    def show_schedule(self):
        doctor_id, day = self.schedule_inputs()
        free = len(service.free_slots(doctor_id, day))
        rows = db.appointments_by_day(doctor_id, day)

        for label, widget in self.cards.items():
            value = free if label == "Free" else sum(row[3] == label.lower() for row in rows)
            widget.config(text=value)

        self.table.delete(*self.table.get_children())
        for number, slot, name, status in rows:
            self.table.insert("", "end", values=(number, slot[11:], name, status), tags=(status,))

    def pick_appointment(self, event):
        """Clicking a row writes its ID in the Appointment ID box."""
        selected = self.table.selection()
        if selected:
            self.number.delete(0, "end")
            self.number.insert(0, self.table.set(selected[0], "ID"))

    def export_csv(self):
        doctor_id, day = self.schedule_inputs()
        rows = db.appointments_by_day(doctor_id, day)
        if not rows:
            raise FormError("No appointments to export")
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", initialfile="daily_schedule.csv",
            filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        # utf-8-sig so Excel shows Arabic names correctly
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(["ID", "Time", "Patient", "Status"])
                writer.writerows(rows)
        except OSError:
            raise FormError("Could not save the file. Close it in Excel and try again")
        messagebox.showinfo("MediSlot", f"Saved to:\n{path}", parent=self)

    def cancel(self):
        number = self.number.get().strip()
        doctor_id, day = self.schedule_inputs()
        require(number)
        number = to_int(number, "Appointment ID")
        if not messagebox.askyesno("Confirm", f"Cancel appointment {number}?", parent=self):
            return
        service.cancel(number)
        messagebox.showinfo("MediSlot", "Cancelled", parent=self)
        self.show_schedule()

    def finish(self):
        number, diagnosis = self.number.get().strip(), self.diagnosis.get().strip()
        self.schedule_inputs()
        require(number, diagnosis)
        service.complete(to_int(number, "Appointment ID"), diagnosis)
        messagebox.showinfo("MediSlot", "Visit saved", parent=self)
        self.diagnosis.delete(0, "end")
        self.show_schedule()

    # ---------------- Patients tab ----------------
    def build_patients_tab(self):
        tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(tab, text="Patients")

        form = ttk.Frame(tab)
        form.pack(fill="x")
        self.name = field(form, 0, "Name", ttk.Entry(form))
        self.phone = field(form, 1, "Phone", ttk.Entry(form))
        self.year = field(form, 2, "Birth year", ttk.Entry(form))
        ttk.Button(tab, text="Add patient", style="Primary.TButton",
                   command=self.add_patient).pack(fill="x", padx=5, pady=10)

        search_bar = ttk.Frame(tab)
        search_bar.pack(fill="x", padx=5)
        ttk.Label(search_bar, text="Search by name or phone").pack(anchor="w")
        self.search_text = ttk.Entry(search_bar)
        self.search_text.pack(side="left", fill="x", expand=True)
        ttk.Button(search_bar, text="Find", command=self.search).pack(side="left", padx=(8, 0))
        self.search_text.bind("<Return>", lambda e: self.search())

        frame, self.found = make_table(tab, ["ID", "Name", "Phone", "Birth year"], height=4)
        frame.pack(fill="both", expand=True, padx=5, pady=10)
        frame, self.visits = make_table(tab, ["Patient", "Date", "Doctor", "Diagnosis"], height=4)
        frame.pack(fill="both", expand=True, padx=5)

    def add_patient(self):
        name, phone, year = (w.get().strip() for w in (self.name, self.phone, self.year))
        require(name, phone, year)
        service.add_patient(name, phone, to_int(year, "Birth year"))
        self.patient.set_items(patients())
        for widget in (self.name, self.phone, self.year):
            widget.delete(0, "end")
        messagebox.showinfo("MediSlot", "Patient added", parent=self)

    def search(self):
        text = self.search_text.get().strip()
        require(text)
        found = db.find_patient(text)
        fill_table(self.found, found)
        fill_table(self.visits, [[p[1], *visit] for p in found for visit in db.history(p[0])])
        if not found:
            messagebox.showwarning("MediSlot", "No patient found", parent=self)


if __name__ == "__main__":
    App().mainloop()
