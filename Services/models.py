from datetime import datetime


class ValidationError(Exception):
    pass


class Doctor:
    def __init__(self, id: int, name: str, specialty: str,
                 shift_start: str, shift_end: str):
        self.id = id
        self.name = name
        self.specialty = specialty
        self.shift_start = shift_start
        self.shift_end = shift_end

    def works_at(self, moment):
        start = datetime.strptime(self.shift_start, "%I:%M %p").time()
        end = datetime.strptime(self.shift_end, "%I:%M %p").time()
        return start <= moment.time() < end


class Patient:
    def __init__(self, name: str, phone: str, birth_year: int):
        self.name = name
        self.phone = phone
        self.birth_year = birth_year

    def validate(self):
        if not self.name.strip():
            raise ValidationError("Name is required")
        if not (self.phone.isdigit() and len(self.phone) == 11):
            raise ValidationError("Phone must be 11 digits")
        if not 1900 <= self.birth_year <= datetime.now().year:
            raise ValidationError("Wrong birth year")


class Appointment:
    def __init__(self, id: int, doctor_id: int, patient_id: int,
                 slot_time: str, status: str):
        self.id = id
        self.doctor_id = doctor_id
        self.patient_id = patient_id
        self.slot_time = slot_time
        self.status = status

    @property
    def time(self):
        return datetime.strptime(self.slot_time, "%Y-%m-%d %H:%M")