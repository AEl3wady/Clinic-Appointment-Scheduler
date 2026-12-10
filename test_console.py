import sys
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent / "Services"))

from database.data import Database
from appointment import AppointmentService
from models import ValidationError

# Temporary database in memory, so the real data is not touched
db = Database(":memory:")
now = datetime(2027, 1, 10, 8, 0)          # fixed time, so results never change
service = AppointmentService(db, now=lambda: now)

first = service.add_patient("Sara Ali", "01000000001", 2000)
second = service.add_patient("Omar Adel", "01000000002", 2001)
service.book(1, first, "2027-01-10 09:00")


def expect_error(title, action):
    try:
        action()
    except ValidationError as error:
        print(f"PASS  {title}: {error}")
        return True
    print(f"FAIL  {title}: no error was raised")
    return False


results = [
    expect_error("Same slot twice", lambda: service.book(1, second, "2027-01-10 09:00")),
    expect_error("Outside shift", lambda: service.book(1, second, "2027-01-10 20:00")),
    expect_error("Cancel 1 hour before", lambda: service.cancel(1)),
    expect_error("Bad input", lambda: service.book(1, second, "tomorrow")),
]

print(f"\n{sum(results)}/{len(results)} tests passed")
db.close()
