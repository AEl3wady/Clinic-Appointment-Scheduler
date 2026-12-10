CREATE TABLE IF NOT EXISTS Doctors(
    id_doctor INTEGER PRIMARY KEY AUTOINCREMENT,
    name_doctor TEXT,
    specialty TEXT,
    shift_start TEXT,
    shift_end TEXT
);

CREATE TABLE IF NOT EXISTS Patients(
    id_patient INTEGER PRIMARY KEY AUTOINCREMENT,
    name_patient TEXT,
    phone_patient TEXT UNIQUE,
    birth_year INTEGER
);

CREATE TABLE IF NOT EXISTS Appointments(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER,
    patient_id INTEGER,
    slot_time TEXT,
    status TEXT,
    FOREIGN KEY (doctor_id) REFERENCES Doctors(id_doctor),
    FOREIGN KEY (patient_id) REFERENCES Patients(id_patient)
);

CREATE TABLE IF NOT EXISTS Visit_Notes(
    id_visit INTEGER PRIMARY KEY,
    doctor_id INTEGER,
    patient_id INTEGER,
    date TEXT,
    diagnosis TEXT,
    FOREIGN KEY (doctor_id) REFERENCES Doctors(id_doctor),
    FOREIGN KEY (patient_id) REFERENCES Patients(id_patient)
);

DROP INDEX IF EXISTS one_booking_per_slot;
CREATE UNIQUE INDEX one_booking_per_slot
ON Appointments(doctor_id, slot_time) WHERE status != 'cancelled';
