from abc import ABC, abstractmethod
from datetime import date, timedelta


# ============================================================
# 1. ІНТЕРФЕЙС ПОСЕРЕДНИКА
# ============================================================

class Mediator(ABC):

    @abstractmethod
    def notify(self, sender: "Component", event: str) -> None:
        pass


# ============================================================
# 2. БАЗОВИЙ КОМПОНЕНТ ФОРМИ
# ============================================================

class Component:

    def __init__(self, name: str):
        self.name = name
        self.enabled = True
        self.visible = True
        self._mediator = None

    def set_mediator(self, mediator: Mediator) -> None:
        self._mediator = mediator

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def set_visible(self, visible: bool) -> None:
        self.visible = visible

    def _changed(self, event: str) -> None:
        # Компонент не знає про інші компоненти - лише повідомляє посередника
        if self._mediator:
            self._mediator.notify(self, event)


# ============================================================
# 3. КОНКРЕТНІ КОМПОНЕНТИ
# ============================================================

class DatePicker(Component):

    def __init__(self, name: str):
        super().__init__(name)
        self.value = None

    def select(self, value: date) -> None:
        self.value = value
        self._changed("date_changed")


class TimeSlotList(Component):

    def __init__(self, name: str):
        super().__init__(name)
        self.slots = []
        self.value = None

    def set_slots(self, slots: list) -> None:
        self.slots = slots
        self.value = None

    def select(self, slot: str) -> None:
        if slot in self.slots:
            self.value = slot
        self._changed("slot_changed")


class Checkbox(Component):

    def __init__(self, name: str):
        super().__init__(name)
        self.checked = False

    def toggle(self, checked: bool) -> None:
        self.checked = checked
        self._changed("checkbox_toggled")


class TextField(Component):

    def __init__(self, name: str):
        super().__init__(name)
        self.value = ""
        self.required = False

    def set_required(self, required: bool) -> None:
        self.required = required

    def input(self, text: str) -> None:
        self.value = text
        self._changed("text_changed")

    def is_valid(self) -> bool:
        if not self.visible or not self.enabled:
            return True
        return not self.required or bool(self.value.strip())


class Button(Component):

    def click(self) -> None:
        self._changed("click")


# ============================================================
# 4. КОНКРЕТНИЙ ПОСЕРЕДНИК - ФОРМА ОФОРМЛЕННЯ ЗАМОВЛЕННЯ
# ============================================================

class OrderFormMediator(Mediator):

    def __init__(self):
        self.delivery_date = DatePicker("Дата доставки")
        self.time_slots = TimeSlotList("Час доставки")
        self.address = TextField("Адреса доставки")
        self.other_recipient = Checkbox("Отримувач інша особа")
        self.recipient_name = TextField("Ім'я отримувача")
        self.recipient_phone = TextField("Телефон отримувача")
        self.self_pickup = Checkbox("Самовивіз з магазину")
        self.submit = Button("Оформити замовлення")

        for c in self._all_components():
            c.set_mediator(self)

        # Початковий стан: поля отримувача приховані
        self.recipient_name.set_visible(False)
        self.recipient_phone.set_visible(False)
        self.address.set_required(True)

    def _all_components(self) -> list:
        return [self.delivery_date, self.time_slots, self.address,
                self.other_recipient, self.recipient_name,
                self.recipient_phone, self.self_pickup, self.submit]

    def _delivery_components(self) -> list:
        return [self.delivery_date, self.time_slots, self.address,
                self.other_recipient, self.recipient_name,
                self.recipient_phone]

    # Вся логіка взаємодії компонентів зосереджена тут
    def notify(self, sender: Component, event: str) -> None:
        if sender is self.delivery_date and event == "date_changed":
            self._on_date_changed()
        elif sender is self.other_recipient and event == "checkbox_toggled":
            self._on_other_recipient_toggled()
        elif sender is self.self_pickup and event == "checkbox_toggled":
            self._on_self_pickup_toggled()
        elif sender is self.submit and event == "click":
            self._on_submit()

    def _on_date_changed(self) -> None:
        slots = self.get_available_slots(self.delivery_date.value)
        self.time_slots.set_slots(slots)
        print(f"[Посередник] Дата {self.delivery_date.value}: доступні слоти {slots}")

    def _on_other_recipient_toggled(self) -> None:
        state = self.other_recipient.checked
        for field in (self.recipient_name, self.recipient_phone):
            field.set_visible(state)
            field.set_required(state)
        print(f"[Посередник] Поля 'Ім'я' та 'Телефон' "
              f"{'показано (обов`язкові)' if state else 'приховано'}")

    def _on_self_pickup_toggled(self) -> None:
        pickup = self.self_pickup.checked
        for c in self._delivery_components():
            c.set_enabled(not pickup)
        print(f"[Посередник] Поля доставки "
              f"{'неактивні (самовивіз)' if pickup else 'знову активні'}")

    def _on_submit(self) -> None:
        errors = self.validate()
        if errors:
            print("[Посередник] Помилки:", "; ".join(errors))
        else:
            print("[Посередник] Замовлення оформлено успішно!")

    @staticmethod
    def get_available_slots(selected: date) -> list:
        today = date.today()
        if selected < today:
            return []
        if selected == today:
            return ["16:00-18:00", "18:00-20:00"]
        if selected.weekday() >= 5:  # вихідні
            return ["10:00-12:00", "12:00-14:00"]
        return ["09:00-12:00", "12:00-15:00", "15:00-18:00", "18:00-21:00"]

    def validate(self) -> list:
        if self.self_pickup.checked:
            return []
        errors = []
        if self.delivery_date.value is None:
            errors.append("не обрано дату")
        if self.time_slots.value is None:
            errors.append("не обрано час")
        for field in (self.address, self.recipient_name, self.recipient_phone):
            if not field.is_valid():
                errors.append(f"поле '{field.name}' обов'язкове")
        return errors


# ============================================================
# 5. ДЕМОНСТРАЦІЯ
# ============================================================

if __name__ == "__main__":
    form = OrderFormMediator()

    print("--- Вибір дати ---")
    form.delivery_date.select(date.today())
    form.delivery_date.select(date.today() + timedelta(days=1))
    form.time_slots.select("12:00-15:00")
    form.address.input("вул. Квіткова, 1")

    print("\n--- Отримувач інша особа ---")
    form.other_recipient.toggle(True)
    form.submit.click()
    form.recipient_name.input("Олена")
    form.recipient_phone.input("+380501234567")
    form.submit.click()

    print("\n--- Самовивіз ---")
    form.self_pickup.toggle(True)
    print("Адреса активна:", form.address.enabled)
    form.submit.click()
    form.self_pickup.toggle(False)
    print("Адреса активна:", form.address.enabled)
