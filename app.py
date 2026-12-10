import csv
import sys
import tempfile
from datetime import date, timedelta
from html import escape
from pathlib import Path

import gradio as gr

sys.path.append(str(Path(__file__).resolve().parent / "Services"))

from database.data import Database
from appointment import AppointmentService
from models import ValidationError

db = Database()
service = AppointmentService(db)


THEME = gr.themes.Soft(primary_hue="teal", neutral_hue="slate", radius_size="lg")

CSS = """
.gradio-container {width: 100% !important; max-width: 960px !important; margin: auto !important}
#header {background: linear-gradient(120deg, #0f766e, #14b8a6); border-radius: 16px; padding: 22px 28px}
#header h1, #header p {color: white !important; margin: 0}
#slots .wrap {display: grid; grid-template-columns: repeat(auto-fill, minmax(105px, 1fr)); gap: 8px}
#slots .wrap label {justify-content: center}
.cards {display: flex; gap: 12px; margin-bottom: 12px}
.card {flex: 1; text-align: center; padding: 14px; border-radius: 14px; border: 1px solid var(--border-color-primary)}
.card b {display: block; font-size: 28px}
table.day {width: 100%; border-collapse: collapse}
table.day th, table.day td {padding: 10px; text-align: left; border-bottom: 1px solid var(--border-color-primary)}
.chip {padding: 3px 12px; border-radius: 99px; font-size: 13px; color: #111}
.booked {background: #fde68a} .done {background: #bbf7d0} .cancelled {background: #fecaca}
"""


def doctors():
    return [(f"Dr. {name} ({specialty})", i) for i, name, specialty, *_ in db.all("SELECT * FROM Doctors")]


def patients():
    return [(f"{name} - {phone}", i) for i, name, phone, _ in db.all("SELECT * FROM Patients")]


def safe(action):
    """Run an action and show rule errors as a popup."""
    try:
        return action()
    except ValidationError as error:
        raise gr.Error(str(error))


def require(*values):
    if any(v is None or v == "" for v in values):
        raise gr.Error("Please fill all fields")


def show_slots(doctor_id, day):
    if not doctor_id or not day:
        return gr.update(choices=[], value=None)
    slots = safe(lambda: service.free_slots(doctor_id, day.strip()))
    if not slots:
        gr.Warning("No free slots on this date, try another day")
    return gr.update(choices=slots, value=None)


def book(doctor_id, patient_id, day, time):
    require(doctor_id, patient_id, day, time)
    number = safe(lambda: service.book(doctor_id, patient_id, f"{day} {time}"))
    gr.Info(f"Booked, appointment ID: {number}")
    return show_slots(doctor_id, day)


def schedule(doctor_id, day):
    require(doctor_id, day)
    rows = db.appointments_by_day(doctor_id, day)
    free = len(safe(lambda: service.free_slots(doctor_id, day)))
    count = lambda status: sum(row[3] == status for row in rows)
    cards = "".join(
        f'<div class="card"><b>{value}</b>{label}</div>'
        for label, value in [("Booked", count("booked")), ("Done", count("done")),
                             ("Cancelled", count("cancelled")), ("Free", free)])
    body = "".join(
        f'<tr><td>{number}</td><td>{slot[11:]}</td><td>{escape(name)}</td>'
        f'<td><span class="chip {status}">{status}</span></td></tr>'
        for number, slot, name, status in rows) or '<tr><td colspan="4">No appointments</td></tr>'
    return (f'<div class="cards">{cards}</div><table class="day"><tr><th>ID</th><th>Time</th>'
            f'<th>Patient</th><th>Status</th></tr>{body}</table>')


def export_csv(doctor_id, day):
    require(doctor_id, day)
    rows = db.appointments_by_day(doctor_id, day)
    if not rows:
        raise gr.Error("No appointments to export")
    path = Path(tempfile.mkdtemp()) / "daily_schedule.csv"
    # utf-8-sig so Excel shows Arabic names correctly
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["ID", "Time", "Patient", "Status"])
        writer.writerows(rows)
    return str(path)


def cancel(number, doctor_id, day):
    require(number, doctor_id, day)
    safe(lambda: service.cancel(int(number)))
    gr.Info("Cancelled")
    return schedule(doctor_id, day)


def finish(number, diagnosis, doctor_id, day):
    require(number, diagnosis, doctor_id, day)
    safe(lambda: service.complete(int(number), diagnosis))
    gr.Info("Visit saved")
    return schedule(doctor_id, day)


def add_patient(name, phone, year):
    require(name, phone, year)
    safe(lambda: service.add_patient(name, phone, int(year)))
    gr.Info("Patient added")
    return gr.update(choices=patients())


def search(text):
    require(text)
    found = db.find_patient(text)
    if not found:
        gr.Warning("No patient found")
    history = [[p[1], *visit] for p in found for visit in db.history(p[0])]
    return [list(p) for p in found] or [["", "", "", ""]], history or [["", "", "", ""]]


with gr.Blocks(title="MediSlot") as app:
    gr.Markdown("#  MediSlot\nClinic Appointment Scheduler", elem_id="header")
    tomorrow = str(date.today() + timedelta(days=1))

    with gr.Tab(" Book") as book_tab:
        with gr.Row():
            doctor = gr.Dropdown(doctors(), value=None, label="Doctor")
            patient = gr.Dropdown(patients(), value=None, label="Patient")
            day = gr.Textbox(value=tomorrow, label="Date (YYYY-MM-DD)")
        time = gr.Radio([], label="Free times (choose a doctor first)", elem_id="slots")
        with gr.Row():
            show = gr.Button("Refresh times")
            confirm = gr.Button("Confirm booking", variant="primary")

        show.click(show_slots, [doctor, day], time)
        doctor.change(show_slots, [doctor, day], time)
        day.submit(show_slots, [doctor, day], time)
        book_tab.select(show_slots, [doctor, day], time)
        confirm.click(book, [doctor, patient, day, time], time)

    with gr.Tab(" Schedule"):
        with gr.Row():
            s_doctor = gr.Dropdown(doctors(), value=None, label="Doctor")
            s_day = gr.Textbox(value=tomorrow, label="Date (YYYY-MM-DD)")
        load = gr.Button("Show schedule", variant="primary")
        table = gr.HTML()
        export = gr.Button("Export CSV")
        report = gr.File(label="Daily report")
        with gr.Row():
            with gr.Column():
                number = gr.Number(label="Appointment ID", precision=0, value=None)
                cancel_button = gr.Button("Cancel appointment", variant="stop")
            with gr.Column():
                diagnosis = gr.Textbox(label="Diagnosis")
                finish_button = gr.Button("Add visit note")

        export.click(export_csv, [s_doctor, s_day], report)
        load.click(schedule, [s_doctor, s_day], table)
        cancel_button.click(cancel, [number, s_doctor, s_day], table)
        finish_button.click(finish, [number, diagnosis, s_doctor, s_day], table)

    with gr.Tab(" Patients"):
        with gr.Row():
            name = gr.Textbox(label="Name")
            phone = gr.Textbox(label="Phone")
            year = gr.Number(label="Birth year", precision=0, value=None)
        add = gr.Button("Add patient", variant="primary")
        with gr.Row(equal_height=True):
            text = gr.Textbox(label="Search by name or phone", scale=4)
            find = gr.Button("Find", scale=1)
        found = gr.Dataframe(headers=["ID", "Name", "Phone", "Birth year"], interactive=False)
        visits = gr.Dataframe(headers=["Patient", "Date", "Doctor", "Diagnosis"], interactive=False)

        add.click(add_patient, [name, phone, year], patient)
        find.click(search, text, [found, visits])

    app.load(lambda: gr.update(choices=patients()), None, patient)

if __name__ == "__main__":
    app.launch(theme=THEME, css=CSS)
