from datetime import datetime, timedelta

from models import Appointment, Doctor, Patient, ValidationError

FORMAT = "%Y-%m-%d %H:%M"


class AppointmentService:
    def __init__(self, db, now=datetime.now):
        self.db = db
        self.now = now

    def add_patient(self, name, phone, birth_year):
        patient = Patient(name, phone, birth_year)
        patient.validate()
        if self.db.one("SELECT 1 FROM Patients WHERE phone_patient = ?", (phone,)):
            raise ValidationError("Phone already registered")
        return self.db.add_patient(name, phone, birth_year)

    def get_doctor(self, doctor_id):
        row = self.db.one("SELECT * FROM Doctors WHERE id_doctor = ?", (doctor_id,))
        if not row:
            raise ValidationError("Doctor not found")
        return Doctor(*row)

    def get_booked(self, appointment_id):
        row = self.db.one("SELECT * FROM Appointments WHERE id = ?", (appointment_id,))
        if not row or row[4] != "booked":
            raise ValidationError("No booked appointment with this ID")
        return Appointment(*row)

    def book(self, doctor_id, patient_id, slot_time):
        try:
            moment = datetime.strptime(slot_time, FORMAT)
        except ValueError:
            raise ValidationError("Use the format YYYY-MM-DD HH:MM")
        doctor = self.get_doctor(doctor_id)
        slot = moment.strftime(FORMAT)
        day = slot[:10] + "%"

        if not self.db.one("SELECT 1 FROM Patients WHERE id_patient = ?", (patient_id,)):
            raise ValidationError("Patient not found")
        if moment <= self.now():
            raise ValidationError("This time is in the past")
        if moment.minute not in (0, 30):
            raise ValidationError("Pick a 30-minute slot")
        if not doctor.works_at(moment):
            raise ValidationError("Doctor is outside working hours")
        if self.db.one("SELECT 1 FROM Appointments WHERE doctor_id = ? AND slot_time = ? "
                       "AND status != 'cancelled'", (doctor_id, slot)):
            raise ValidationError("This appointment is already booked")
        if self.db.one("SELECT 1 FROM Appointments WHERE patient_id = ? AND slot_time LIKE ? "
                       "AND status != 'cancelled'", (patient_id, day)):
            raise ValidationError("You already have a visit that day")
        count = self.db.one("SELECT COUNT(*) FROM Appointments WHERE doctor_id = ? "
                            "AND slot_time LIKE ? AND status != 'cancelled'", (doctor_id, day))[0]
        if count >= 16:
            raise ValidationError("Doctor is fully booked")
        return self.db.add_appointment(doctor_id, patient_id, slot)

    def cancel(self, appointment_id):
        appointment = self.get_booked(appointment_id)
        if appointment.time - self.now() < timedelta(hours=2):
            raise ValidationError("Cancel at least 2 hours before the visit")
        self.db.set_status(appointment_id, "cancelled")

    def complete(self, appointment_id, diagnosis):
        appointment = self.get_booked(appointment_id)
        if appointment.time > self.now():
            raise ValidationError("Visit has not happened yet")
        if not diagnosis.strip():
            raise ValidationError("Diagnosis is required")
        self.db.add_visit_note(appointment.doctor_id, appointment.patient_id,
                               appointment.slot_time[:10], diagnosis)
        self.db.set_status(appointment_id, "done")

    def free_slots(self, doctor_id, date):
        doctor = self.get_doctor(doctor_id)
        try:
            slot = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise ValidationError("Use the format YYYY-MM-DD")
        day = slot.date()
        taken = {row[1] for row in self.db.appointments_by_day(doctor_id, str(day))
                 if row[3] != "cancelled"}
        if len(taken) >= 16:
            return []
        free = []
        while slot.date() == day:
            if doctor.works_at(slot) and slot > self.now() and slot.strftime(FORMAT) not in taken:
                free.append(slot.strftime("%H:%M"))
            slot += timedelta(minutes=30)
        return free
