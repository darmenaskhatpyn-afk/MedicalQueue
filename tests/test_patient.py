import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main
from patient import Doctor, Patient


class TestPatient(unittest.TestCase):

    def test_patient_creation(self):
        patient = Patient("101", "Ali", "+77010000001", 2004)

        self.assertEqual(patient.patient_id, "101")
        self.assertEqual(patient.name, "Ali")
        self.assertEqual(patient.phone, "+77010000001")
        self.assertEqual(patient.birth_year, 2004)

    def test_patient_display(self):
        patient = Patient("102", "Dana", "+77010000002", 1999)

        result = patient.display()

        self.assertIn("Dana", result)
        self.assertIn("+77010000002", result)

    def test_count_patients(self):
        main.patients.clear()
        main.patients.append(Patient("103", "Aru", "+77010000003", 2001))

        output = io.StringIO()
        with redirect_stdout(output):
            main.count_patients()

        self.assertIn("Total patients: 1", output.getvalue())
        main.patients.clear()


class TestBooking(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patcher = patch.object(main, "DATA_FILE", Path(self.tmp.name) / "d.json")
        self.patcher.start()
        self.clear()
        main.patients.append(Patient("101", "Ali", "+77010000001", 2004))
        main.patients.append(Patient("102", "Dana", "+77010000002", 1999))
        doctor = Doctor("D1", "Serik", "Therapist")
        doctor.add_slot("2026-12-10 09:00")
        main.doctors.append(doctor)

    def tearDown(self):
        self.clear()
        self.patcher.stop()
        self.tmp.cleanup()

    def clear(self):
        main.patients.clear()
        main.doctors.clear()
        main.appointments.clear()

    def run_with_input(self, func, *answers):
        output = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            func()
        return output.getvalue()

    def test_booking_sends_sms(self):
        text = self.run_with_input(main.book_appointment, "101", "D1", "1")

        self.assertIn("Ticket #1", text)
        self.assertIn("[SMS -> +77010000001]", text)

    def test_slot_cannot_be_booked_twice(self):
        self.run_with_input(main.book_appointment, "101", "D1", "1")
        text = self.run_with_input(main.book_appointment, "102", "D1")

        self.assertIn("No free slots!", text)
        self.assertEqual(len(main.appointments), 1)

    def test_cancel_frees_slot(self):
        self.run_with_input(main.book_appointment, "101", "D1", "1")
        self.run_with_input(main.cancel_appointment, "1")

        self.assertEqual(main.free_slots(main.doctors[0]), ["2026-12-10 09:00"])

    def test_export_queue(self):
        self.run_with_input(main.book_appointment, "101", "D1", "1")
        path = Path(self.tmp.name) / "queue.csv"

        with redirect_stdout(io.StringIO()):
            main.export_queue(path)

        self.assertIn("101", path.read_text(encoding="utf-8-sig"))

    def test_doctor_workload(self):
        self.run_with_input(main.book_appointment, "101", "D1", "1")
        text = self.run_with_input(main.show_doctor_workload)

        self.assertIn("1/1 slots booked (100%)", text)


if __name__ == "__main__":
    unittest.main()
