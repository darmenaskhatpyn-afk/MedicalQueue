import csv
import json
import re
from datetime import date, datetime
from pathlib import Path

from patient import Appointment, Doctor, Patient


DATA_FILE = Path(__file__).with_name("data.json")

patients = []
doctors = []
appointments = []


# ---------- Деректерді сақтау ----------

def save_data():
    data = {
        "patients": [vars(p) for p in patients],
        "doctors": [vars(d) for d in doctors],
        "appointments": [vars(a) for a in appointments],
    }
    DATA_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def load_data():
    if not DATA_FILE.exists():
        return
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    patients[:] = [Patient(**item) for item in data["patients"]]
    doctors[:] = [Doctor(**item) for item in data["doctors"]]
    appointments[:] = [Appointment(**item) for item in data["appointments"]]


# ---------- Көмекші функциялар ----------

def find_patient(patient_id):
    return next((p for p in patients if p.patient_id == patient_id), None)


def find_doctor(doctor_id):
    return next((d for d in doctors if d.doctor_id == doctor_id), None)


def free_slots(doctor):
    busy = {
        a.slot for a in appointments
        if a.doctor_id == doctor.doctor_id and a.status != "cancelled"
    }
    return [slot for slot in doctor.slots if slot not in busy]


def waiting_queue():
    waiting = [a for a in appointments if a.status == "waiting"]
    return sorted(waiting, key=lambda a: (a.slot, a.ticket))


def send_sms(phone, text):
    # Имитация: нақты SMS жіберу үшін SMS-провайдердің API-і қосылады.
    print(f"[SMS -> {phone}] {text}")


# ---------- Пациенттер ----------

def add_patient():
    patient_id = input("Patient ID: ").strip()
    name = input("Patient name: ").strip()
    phone = input("Phone (+7XXXXXXXXXX): ").strip()
    year = input("Birth year: ").strip()

    if not (patient_id and name):
        print("ID and name cannot be empty!")
        return

    if find_patient(patient_id):
        print("This ID already exists!")
        return

    if not re.fullmatch(r"\+7\d{10}", phone):
        print("Wrong phone format!")
        return

    if not (year.isdigit() and 1900 <= int(year) <= date.today().year):
        print("Wrong birth year!")
        return

    patients.append(Patient(patient_id, name, phone, int(year)))
    save_data()
    print("Patient added successfully!")


def show_patients():
    if not patients:
        print("Patient list is empty!")
        return

    for patient in patients:
        print(patient.display())


def search_patient():
    patient_id = input("Enter Patient ID: ").strip()

    found = False

    for patient in patients:
        if patient.patient_id == patient_id:
            print(patient.display())
            print("Medical history:")
            for record in patient.history or ["no records"]:
                print(f"   {record}")
            print("Appointments:")
            own = [a for a in appointments if a.patient_id == patient_id]
            for appointment in own:
                print(f"   {appointment.display()}")
            if not own:
                print("   no appointments")
            found = True
            break

    if not found:
        print("Patient not found!")


def add_medical_record():
    patient = find_patient(input("Patient ID: ").strip())
    if not patient:
        print("Patient not found!")
        return

    text = input("Record (diagnosis, notes): ").strip()
    if not text:
        print("Record cannot be empty!")
        return

    patient.add_record(f"{date.today().isoformat()}: {text}")
    save_data()
    print("Record saved!")


# ---------- Дәрігерлер және кесте ----------

def add_doctor():
    doctor_id = input("Doctor ID: ").strip()
    name = input("Doctor name: ").strip()
    specialty = input("Specialty: ").strip()

    if not (doctor_id and name and specialty):
        print("Fields cannot be empty!")
        return

    if find_doctor(doctor_id):
        print("This ID already exists!")
        return

    doctors.append(Doctor(doctor_id, name, specialty))
    save_data()
    print("Doctor added successfully!")


def add_slot():
    doctor = find_doctor(input("Doctor ID: ").strip())
    if not doctor:
        print("Doctor not found!")
        return

    text = input("Date and time (YYYY-MM-DD HH:MM): ").strip()
    try:
        slot = datetime.strptime(text, "%Y-%m-%d %H:%M").strftime("%Y-%m-%d %H:%M")
    except ValueError:
        print("Wrong date format!")
        return

    if not doctor.add_slot(slot):
        print("This slot already exists!")
        return

    save_data()
    print("Slot added!")


def show_schedule():
    if not doctors:
        print("No doctors yet!")
        return

    for doctor in doctors:
        print(doctor.display())
        free = free_slots(doctor)
        for slot in doctor.slots:
            print(f"   {slot}  {'free' if slot in free else 'booked'}")


# ---------- Онлайн-жазылу және электронды кезек ----------

def book_appointment():
    patient = find_patient(input("Patient ID: ").strip())
    if not patient:
        print("Patient not found!")
        return

    doctor = find_doctor(input("Doctor ID: ").strip())
    if not doctor:
        print("Doctor not found!")
        return

    free = free_slots(doctor)
    if not free:
        print("No free slots!")
        return

    for number, slot in enumerate(free, start=1):
        print(f"{number}. {slot}")

    choice = input("Slot number: ").strip()
    if not (choice.isdigit() and 1 <= int(choice) <= len(free)):
        print("Invalid choice!")
        return

    slot = free[int(choice) - 1]
    if any(a.patient_id == patient.patient_id and a.slot == slot
           and a.status != "cancelled" for a in appointments):
        print("Patient already has an appointment at this time!")
        return

    ticket = max((a.ticket for a in appointments), default=0) + 1
    appointments.append(
        Appointment(ticket, patient.patient_id, doctor.doctor_id, slot)
    )
    save_data()
    print(f"Booked! Ticket #{ticket}")
    send_sms(patient.phone, f"Ticket #{ticket}: Dr. {doctor.name}, {slot}")


def show_queue():
    queue = waiting_queue()
    if not queue:
        print("Queue is empty!")
        return

    for appointment in queue:
        print(appointment.display())


def call_next():
    doctor_id = input("Doctor ID: ").strip()
    queue = [a for a in waiting_queue() if a.doctor_id == doctor_id]

    if not queue:
        print("Queue is empty!")
        return

    current = queue[0]
    current.status = "called"
    save_data()
    print(f"Now serving ticket #{current.ticket}")
    send_sms(find_patient(current.patient_id).phone,
             f"Ticket #{current.ticket}: please enter the room")

    if len(queue) > 1:
        following = queue[1]
        send_sms(find_patient(following.patient_id).phone,
                 f"Ticket #{following.ticket}: you are next")


def cancel_appointment():
    number = input("Ticket number: ").strip()
    appointment = next(
        (a for a in appointments
         if str(a.ticket) == number and a.status == "waiting"), None
    )
    if not appointment:
        print("Ticket not found!")
        return

    appointment.status = "cancelled"
    save_data()
    print("Appointment cancelled!")
    send_sms(find_patient(appointment.patient_id).phone,
             f"Ticket #{appointment.ticket} was cancelled")


def send_reminders():
    day = input("Date (YYYY-MM-DD): ").strip()
    count = 0
    for appointment in waiting_queue():
        if appointment.slot.startswith(day + " "):
            send_sms(find_patient(appointment.patient_id).phone,
                     f"Reminder: you have a visit at {appointment.slot}")
            count += 1
    print(f"Reminders sent: {count}")


def calculate_average_wait(minutes_per_visit=15):
    queue = waiting_queue()
    if not queue:
        print("Queue is empty!")
        return

    position = {}
    total = 0
    for appointment in queue:
        ahead = position.get(appointment.doctor_id, 0)
        total += ahead * minutes_per_visit
        position[appointment.doctor_id] = ahead + 1

    print(f"Average waiting time: {total / len(queue):.1f} min")


def count_patients():
    print(f"Total patients: {len(patients)}")


def search_by_name():
    query = input("Name contains: ").strip().lower()
    found = [p for p in patients if query and query in p.name.lower()]

    if not found:
        print("Patient not found!")
        return

    for patient in found:
        print(patient.display())


def show_doctor_workload():
    if not doctors:
        print("No doctors yet!")
        return

    for doctor in doctors:
        total = len(doctor.slots)
        booked = total - len(free_slots(doctor))
        percent = 100 * booked / total if total else 0
        print(f"{doctor.display()}: {booked}/{total} slots booked ({percent:.0f}%)")


def export_queue(path=None):
    path = path or DATA_FILE.with_name("queue.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["ticket", "patient_id", "doctor_id", "slot", "status"])
        for a in waiting_queue():
            writer.writerow([a.ticket, a.patient_id, a.doctor_id, a.slot, a.status])
    print(f"Queue exported: {path.name}")


def menu():
    load_data()
    while True:
        print("\n===== MEDICAL CENTER QUEUE SYSTEM =====")
        print("1. Add patient")
        print("2. Show patients")
        print("3. Search patient")
        print("4. Add medical record")
        print("5. Add doctor")
        print("6. Add schedule slot")
        print("7. Show schedule")
        print("8. Book appointment")
        print("9. Show queue")
        print("10. Call next patient")
        print("11. Cancel appointment")
        print("12. Send SMS reminders")
        print("13. Average waiting time")
        print("14. Count patients")
        print("15. Search patient by name")
        print("16. Doctor workload")
        print("17. Export queue to CSV")
        print("0. Exit")

        choice = input("Choose option: ").strip()

        if choice == "1":
            add_patient()
        elif choice == "2":
            show_patients()
        elif choice == "3":
            search_patient()
        elif choice == "4":
            add_medical_record()
        elif choice == "5":
            add_doctor()
        elif choice == "6":
            add_slot()
        elif choice == "7":
            show_schedule()
        elif choice == "8":
            book_appointment()
        elif choice == "9":
            show_queue()
        elif choice == "10":
            call_next()
        elif choice == "11":
            cancel_appointment()
        elif choice == "12":
            send_reminders()
        elif choice == "13":
            calculate_average_wait()
        elif choice == "14":
            count_patients()
        elif choice == "15":
            search_by_name()
        elif choice == "16":
            show_doctor_workload()
        elif choice == "17":
            export_queue()
        elif choice == "0":
            print("Program finished.")
            break
        else:
            print("Invalid choice!")


if __name__ == "__main__":
    menu()
