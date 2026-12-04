class Patient:
    """Пациенттің электронды картасы."""

    def __init__(self, patient_id, name, phone, birth_year, history=None):
        self.patient_id = patient_id
        self.name = name
        self.phone = phone
        self.birth_year = birth_year
        self.history = history if history is not None else []

    def add_record(self, text):
        self.history.append(text)

    def display(self):
        return (
            f"ID: {self.patient_id}, "
            f"Name: {self.name}, "
            f"Phone: {self.phone}, "
            f"Birth year: {self.birth_year}"
        )


class Doctor:
    """Дәрігер және оның қабылдау кестесі."""

    def __init__(self, doctor_id, name, specialty, slots=None):
        self.doctor_id = doctor_id
        self.name = name
        self.specialty = specialty
        self.slots = slots if slots is not None else []

    def add_slot(self, slot):
        if slot in self.slots:
            return False
        self.slots.append(slot)
        self.slots.sort()
        return True

    def display(self):
        return f"ID: {self.doctor_id}, Dr. {self.name}, {self.specialty}"


class Appointment:
    """Электронды кезектегі талон."""

    def __init__(self, ticket, patient_id, doctor_id, slot, status="waiting"):
        self.ticket = ticket
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.slot = slot
        self.status = status

    def display(self):
        return (
            f"Ticket #{self.ticket}: patient {self.patient_id}, "
            f"doctor {self.doctor_id}, {self.slot}, {self.status}"
        )
