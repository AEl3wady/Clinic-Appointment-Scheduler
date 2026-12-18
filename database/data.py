import sqlite3
from pathlib import Path

BASE = Path(__file__).parent

DOCTORS = [
    ("Ahmed Elewady", "Children", "9:00 AM", "5:00 PM"),
    ("Ahmed Esawy", "Children", "11:00 AM", "8:00 PM"),
    ("Ahmed Abo Shehata", "Children", "2:00 PM", "9:00 PM"),
]


class Database:
    def __init__(self, path=BASE / "database.db"):
        self.con = sqlite3.connect(path, check_same_thread=False)
        self.con.execute("PRAGMA foreign_keys = ON")
        self.con.executescript((BASE / "database.sql").read_text(encoding="utf-8"))
        if not self.one("SELECT 1 FROM Doctors"):
            self.con.executemany(
                "INSERT INTO Doctors (name_doctor, specialty, shift_start, shift_end) VALUES (?, ?, ?, ?)",
                DOCTORS)
            self.con.commit()

    def one(self, sql, params=()):
        return self.con.execute(sql, params).fetchone()

    def all(self, sql, params=()):
        return self.con.execute(sql, params).fetchall()

    def run(self, sql, params=()):
        with self.con:
            return self.con.execute(sql, params)

    def close(self):
        self.con.close()

    # patients
    def add_patient(self, name, phone, birth_year):
        return self.run(
            "INSERT INTO Patients (name_patient, phone_patient, birth_year) VALUES (?, ?, ?)",
            (name, phone, birth_year)).lastrowid

    def find_patient(self, text):
        return self.all(
            "SELECT * FROM Patients WHERE name_patient LIKE ? OR phone_patient = ?",
            (f"%{text}%", text))

    # appointments
    def add_appointment(self, doctor_id, patient_id, slot_time):
        return self.run(
            "INSERT INTO Appointments (doctor_id, patient_id, slot_time, status) VALUES (?, ?, ?, 'booked')",
            (doctor_id, patient_id, slot_time)).lastrowid

    def set_status(self, appointment_id, status):
        self.run("UPDATE Appointments SET status = ? WHERE id = ?", (status, appointment_id))

    def appointments_by_day(self, doctor_id, date):
        return self.all("""
            SELECT a.id, a.slot_time, p.name_patient, a.status
            FROM Appointments a JOIN Patients p ON p.id_patient = a.patient_id
            WHERE a.doctor_id = ? AND a.slot_time LIKE ?
            ORDER BY a.slot_time""", (doctor_id, f"{date}%"))

    # visit notes
    def add_visit_note(self, doctor_id, patient_id, date, diagnosis):
        return self.run(
            "INSERT INTO Visit_Notes (doctor_id, patient_id, date, diagnosis) VALUES (?, ?, ?, ?)",
            (doctor_id, patient_id, date, diagnosis)).lastrowid

    def history(self, patient_id):
        return self.all("""
            SELECT v.date, d.name_doctor, v.diagnosis
            FROM Visit_Notes v LEFT JOIN Doctors d ON d.id_doctor = v.doctor_id
            WHERE v.patient_id = ? ORDER BY v.date DESC""", (patient_id,))
