"""Бизнес-логика.
Ответственный: Евгения, ветка feature/service.
"""
from typing import Optional
from modules.models import (
    Ticket,
    STATUSES,
    CATEGORIES,
    ValidationError,
    RecordNotFoundError,
)


class TicketService:
    """Сервис бизнес-логики для работы с обращениями службы поддержки Love of Cooking."""

    # Словарь допустимых переходов статусов по ТЗ
    STATUS_TRANSITIONS = {
        "новое": ["в работе"],
        "в работе": ["ожидает ответа", "закрыто"],
        "ожидает ответа": ["в работе", "закрыто"],
        "закрыто": [],
    }

    def __init__(self, db):
        self.db = db

    def create_ticket(self, author: str, subject: str, description: str, category: str) -> int:
        """Проверяет поля и создаёт новое обращение со статусом 'новое'."""
        if not isinstance(author, str) or not author.strip():
            raise ValidationError("Автор обращения не может быть пустым.")
        if not isinstance(subject, str) or not subject.strip():
            raise ValidationError("Тема обращения не может быть пустой.")
        if not isinstance(description, str) or not description.strip():
            raise ValidationError("Описание обращения не может быть пустым.")
        if category not in CATEGORIES:
            raise ValidationError(
                f"Недопустимая категория '{category}'. Доступные: {', '.join(CATEGORIES)}."
            )

        ticket = Ticket(
            author=author.strip(),
            subject=subject.strip(),
            description=description.strip(),
            category=category,
            status="новое",
        )
        return self.db.add_ticket(ticket)

    def change_status(self, ticket_id: int, new_status: str) -> None:
        """Меняет статус обращения согласно словарю допустимых переходов."""
        if new_status not in STATUSES:
            raise ValidationError(
                f"Недопустимый статус '{new_status}'. Доступные: {', '.join(STATUSES)}."
            )

        ticket = self.db.get_ticket(ticket_id)
        if ticket is None:
            raise RecordNotFoundError(f"Обращение с ID {ticket_id} не найдено.")

        allowed_next = self.STATUS_TRANSITIONS.get(ticket.status, [])
        if new_status not in allowed_next:
            raise ValidationError(
                f"Недопустимый переход статуса: из '{ticket.status}' нельзя перевести в '{new_status}'."
            )

        ticket.status = new_status
        self.db.update_ticket(ticket)

    def assign(self, ticket_id: int, employee_id: int) -> None:
        """Назначает ответственного сотрудника на обращение."""
        ticket = self.db.get_ticket(ticket_id)
        if ticket is None:
            raise RecordNotFoundError(f"Обращение с ID {ticket_id} не найдено.")

        employees = self.db.get_employees()
        employee_exists = any(
            (emp["id"] if isinstance(emp, dict) else emp.id) == employee_id
            for emp in employees
        )
        if not employee_exists:
            raise RecordNotFoundError(f"Сотрудник с ID {employee_id} не найден.")

        ticket.assignee_id = employee_id
        self.db.update_ticket(ticket)

    def add_comment(self, ticket_id: int, employee_id: int, text: str) -> None:
        """Проверяет непустой комментарий и существование обращения/сотрудника."""
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("Текст комментария не может быть пустым.")

        ticket = self.db.get_ticket(ticket_id)
        if ticket is None:
            raise RecordNotFoundError(f"Обращение с ID {ticket_id} не найдено.")

        employees = self.db.get_employees()
        employee_exists = any(
            (emp["id"] if isinstance(emp, dict) else emp.id) == employee_id
            for emp in employees
        )
        if not employee_exists:
            raise RecordNotFoundError(f"Сотрудник с ID {employee_id} не найден.")

        self.db.add_comment(ticket_id, employee_id, text.strip())

    def list_tickets(
        self,
        status: Optional[str] = None,
        category: Optional[str] = None,
        assignee_id: Optional[int] = None,
    ) -> list:
        """Возвращает список обращений с фильтрацией."""
        if status is not None and status not in STATUSES:
            raise ValidationError(f"Недопустимый статус для фильтрации: '{status}'.")
        if category is not None and category not in CATEGORIES:
            raise ValidationError(f"Недопустимая категория для фильтрации: '{category}'.")

        return self.db.get_tickets(status=status, category=category, assignee_id=assignee_id)

    def update_ticket(self, ticket: Ticket) -> None:
        """Проверяет корректность полей и обновляет обращение."""
        if not isinstance(ticket.author, str) or not ticket.author.strip():
            raise ValidationError("Автор обращения не может быть пустым.")
        if not isinstance(ticket.subject, str) or not ticket.subject.strip():
            raise ValidationError("Тема обращения не может быть пустой.")
        if not isinstance(ticket.description, str) or not ticket.description.strip():
            raise ValidationError("Описание обращения не может быть пустым.")
        if ticket.category not in CATEGORIES:
            raise ValidationError(f"Недопустимая категория: '{ticket.category}'.")
        if ticket.status not in STATUSES:
            raise ValidationError(f"Недопустимый статус: '{ticket.status}'.")

        self.db.update_ticket(ticket)

    def delete_ticket(self, ticket_id: int) -> None:
        """Удаляет обращение по ID."""
        ticket = self.db.get_ticket(ticket_id)
        if ticket is None:
            raise RecordNotFoundError(f"Обращение с ID {ticket_id} не найдено.")

        self.db.delete_ticket(ticket_id)

    def status_stats(self) -> dict:
        """Возвращает статистику по всем 4 статусам (0, если обращений нет)."""
        raw_stats = self.db.count_by_status()
        return {status: raw_stats.get(status, 0) for status in STATUSES}