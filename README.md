# MediSlot - Clinic Appointment Scheduler

Book clinic visits without double-booking a doctor, and keep patient history.

## Run
```
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:7860. The database and 3 sample doctors are created on first run.

Console version: `python Services/main.py`  
Tests: `python test_console.py`

## Structure (3 tiers)
| Tier | Files |
|---|---|
| UI | `app.py` (Gradio), `Services/main.py` (console) |
| Logic | `Services/appointment.py`, `Services/models.py` |
| Data | `database/data.py`, `database/database.sql` |

Tables: Doctors, Patients, Appointments, Visit_Notes.

## Business rules
1. The same doctor and time cannot be booked twice.
2. The time must be inside the doctor's shift and in the future.
3. Cancel only 2 or more hours before the visit.
4. One appointment per patient per day.
5. Appointments start on :00 or :30.
6. At most 16 appointments per doctor per day.
7. Phone number is 11 digits and unique.
8. A visit note can be added only after the visit time.

## Diagrams
![Use case](diagrams/1_use_case.png)
![Activity](diagrams/2_activity.png)
![Sequence](diagrams/3_sequence.png)
![Data flow](diagrams/4_data_flow.png)

## 2-minute demo
1. (20s) Patients tab: add a patient.
2. (30s) Book tab: pick a doctor and a free time, confirm.
3. (25s) Book the same patient again that day to show the error.
4. (25s) Schedule tab: show the day, cancel, export CSV.
5. (20s) Run `test_console.py`.
