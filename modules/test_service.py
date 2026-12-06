from datetime import datetime
from modules.models import Ticket, Employee, Comment, ValidationError, RecordNotFoundError
from modules.service import TicketService


class FakeDatabase:
    """Заглушка БД в памяти для тестирования TicketService без PostgreSQL."""

    def __init__(self):
        self.tickets = []
        self.employees = [
            Employee(id=1, name="Анна Смирнова"),
            Employee(id=2, name="Иван Петров"),
        ]
        self.comments = []
        self._next_id = 1

    def add_ticket(self, ticket: Ticket) -> int:
        ticket.id = self._next_id
        ticket.created_at = datetime.now()
        self._next_id += 1
        self.tickets.append(ticket)
        return ticket.id

    def get_ticket(self, ticket_id: int):
        for t in self.tickets:
            if t.id == ticket_id:
                return t
        raise RecordNotFoundError(f"Обращение с ID {ticket_id} не найдено.")

    def get_tickets(self, status=None, category=None, assignee_id=None) -> list:
        result = self.tickets
        if status is not None:
            result = [t for t in result if t.status == status]
        if category is not None:
            result = [t for t in result if t.category == category]
        if assignee_id is not None:
            result = [t for t in result if t.assignee_id == assignee_id]
        return result

    def update_ticket(self, ticket: Ticket) -> None:
        for i, t in enumerate(self.tickets):
            if t.id == ticket.id:
                self.tickets[i] = ticket
                return
        raise RecordNotFoundError(f"Обращение с ID {ticket.id} не найдено.")

    def delete_ticket(self, ticket_id: int) -> None:
        ticket = self.get_ticket(ticket_id)
        self.tickets.remove(ticket)

    def get_employees(self) -> list:
        return self.employees

    def add_comment(self, ticket_id: int, employee_id: int, text: str) -> None:
        self.comments.append(
            Comment(
                id=len(self.comments) + 1,
                ticket_id=ticket_id,
                employee_id=employee_id,
                text=text,
                created_at=datetime.now(),
            )
        )

    def count_by_status(self) -> dict:
        counts = {}
        for t in self.tickets:
            counts[t.status] = counts.get(t.status, 0) + 1
        return counts


def run_tests():
    db = FakeDatabase()
    service = TicketService(db)

    print("1. Создание корректного обращения...")
    tid = service.create_ticket(
        author="Мария",
        subject="Холодный суп",
        description="Привезли борщ холодным, опоздали на 20 минут",
        category="доставка",
    )
    print(f"   Успех! Создан тикет ID = {tid}")

    print("2. Проверка ошибки при пустом описании...")
    try:
        service.create_ticket("Олег", "Вопрос", "   ", "меню")
    except ValidationError as e:
        print(f"   Ожидаемая ошибка поймана: {e}")

    print("3. Проверка недопустимого перехода (новое -> закрыто)...")
    try:
        service.change_status(tid, "закрыто")
    except ValidationError as e:
        print(f"   Ожидаемая ошибка поймана: {e}")

    print("4. Корректный переход (новое -> в работе -> закрыто) и комментарий...")
    service.change_status(tid, "в работе")
    service.assign(tid, 1)
    service.add_comment(tid, 1, "Связались с клиентом, оформили промокод на скидку.")
    service.change_status(tid, "закрыто")
    print("   Успех! Статус обновлён до 'закрыто'.")

    print("5. Проверка запрета выхода из 'закрыто'...")
    try:
        service.change_status(tid, "в работе")
    except ValidationError as e:
        print(f"   Ожидаемая ошибка поймана: {e}")

    print("6. Статистика по статусам:")
    print("  ", service.status_stats())


if __name__ == "__main__":
    run_tests()
    