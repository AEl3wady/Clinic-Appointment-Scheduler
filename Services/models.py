from dataclasses import dataclass
from datetime import datetime


class ValidationError(Exception):
    pass


@dataclass
class Doctor:
    id: int
    name: str
    specialty: str
    shift_start: str
    shift_end: str

    def works_at(self, moment):
        start = datetime.strptime(self.shift_start, "%I:%M %p").time()
        end = datetime.strptime(self.shift_end, "%I:%M %p").time()
        return start <= moment.time() < end


@dataclass
class Patient:
    name: str
    phone: str
    birth_year: int

    def validate(self):
        if not self.name.strip():
            raise ValidationError("Name is required")
        if not (self.phone.isdigit() and len(self.phone) == 11):
            raise ValidationError("Phone must be 11 digits")
        if not 1900 <= self.birth_year <= datetime.now().year:
            raise ValidationError("Wrong birth year")


@dataclass
class Appointment:
    id: int
    doctor_id: int
    patient_id: int
    slot_time: str
    status: str

    @property
    def time(self):
        return datetime.strptime(self.slot_time, "%Y-%m-%d %H:%M")
