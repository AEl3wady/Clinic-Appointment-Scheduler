import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from database.data import Database
from appointment import AppointmentService
from models import ValidationError

db = Database()
service = AppointmentService(db)

while True:
    print("\n1) Add patient  2) Search  3) Book  4) Day schedule  5) Cancel  "
          "6) Free slots  7) Finish visit  8) History  0) Exit")
    choice = input("Choose: ")
    try:
        if choice == "1":
            print("Patient ID:", service.add_patient(
                input("Name: "), input("Phone: "), int(input("Birth year: "))))
        elif choice == "2":
            print(*db.find_patient(input("Name or phone: ")), sep="\n")
        elif choice == "3":
            print("Booked, ID:", service.book(
                int(input("Doctor ID: ")), int(input("Patient ID: ")),
                input("Time (YYYY-MM-DD HH:MM): ")))
        elif choice == "4":
            print(*db.appointments_by_day(int(input("Doctor ID: ")), input("Date (YYYY-MM-DD): ")), sep="\n")
        elif choice == "5":
            service.cancel(int(input("Appointment ID: ")))
            print("Cancelled")
        elif choice == "6":
            slots = service.free_slots(int(input("Doctor ID: ")), input("Date (YYYY-MM-DD): "))
            print(", ".join(slots) or "No free slots")
        elif choice == "7":
            service.complete(int(input("Appointment ID: ")), input("Diagnosis: "))
            print("Saved")
        elif choice == "8":
            print(*db.history(int(input("Patient ID: "))), sep="\n")
        elif choice == "0":
            break
    except ValidationError as error:
        print(error)
    except ValueError:
        print("Invalid number")

db.close()
