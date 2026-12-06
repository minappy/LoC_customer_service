"""Бизнес-логика службы поддержки Love of Cooking.

Сервис проверяет данные и правила (обязательное описание, допустимые
переходы статусов), а хранение делегирует классу Database.
Ошибки данных: ValidationError; отсутствие записей: RecordNotFoundError
(его бросает Database).
"""

from typing import Optional
from modules.models import CATEGORIES, STATUSES, Ticket, ValidationError

class TicketService:
    """Бизнес-логика работы с обращениями."""

    # Допустимые переходы статусов. Из "закрыто" выхода нет.
    STATUS_TRANSITIONS = {
        "новое": ["в работе"],
        "в работе": ["ожидает ответа", "закрыто"],
        "ожидает ответа": ["в работе", "закрыто"],
        "закрыто": [],
    }

    def __init__(self, db):
        self.db = db

    # ------------------------------------------------------------------
    #  Внутренние проверки
    # ------------------------------------------------------------------
    @staticmethod
    def _require_text(value, message: str) -> str:
        """Возвращает строку без пробелов по краям или бросает ValidationError."""
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(message)
        return value.strip()

    @staticmethod
    def _require_category(category: str) -> None:
        if category not in CATEGORIES:
            raise ValidationError(
                f"Недопустимая категория '{category}'. "
                f"Доступные: {', '.join(CATEGORIES)}."
            )

    @staticmethod
    def _require_status(status: str) -> None:
        if status not in STATUSES:
            raise ValidationError(
                f"Недопустимый статус '{status}'. "
                f"Доступные: {', '.join(STATUSES)}."
            )

    def _check_transition(self, current: str, new: str) -> None:
        """Проверяет, что переход из статуса current в new разрешён."""
        if new not in self.STATUS_TRANSITIONS.get(current, []):
            raise ValidationError(
                f"Недопустимый переход статуса: из '{current}' "
                f"нельзя перевести в '{new}'."
            )

    # ------------------------------------------------------------------
    #  Обращения
    # ------------------------------------------------------------------
    def create_ticket(self, author: str, subject: str,
                      description: str, category: str) -> int:
        """Проверяет поля и создаёт обращение со статусом 'новое'. Возвращает id."""
        author = self._require_text(author, "Автор обращения не может быть пустым.")
        subject = self._require_text(subject, "Тема обращения не может быть пустой.")
        description = self._require_text(
            description, "Описание обращения не может быть пустым."
        )
        self._require_category(category)

        ticket = Ticket(
            author=author,
            subject=subject,
            description=description,
            category=category,
            status="новое",
        )
        return self.db.add_ticket(ticket)

    def change_status(self, ticket_id: int, new_status: str) -> None:
        """Меняет статус обращения по правилам переходов."""
        self._require_status(new_status)
        ticket = self.db.get_ticket(ticket_id)
        self._check_transition(ticket.status, new_status)
        ticket.status = new_status
        self.db.update_ticket(ticket)

    def assign(self, ticket_id: int, employee_id: int) -> None:
        """Назначает ответственного сотрудника."""
        ticket = self.db.get_ticket(ticket_id)
        self.db.get_employee(employee_id)  # нет сотрудника -> RecordNotFoundError
        ticket.assignee_id = employee_id
        self.db.update_ticket(ticket)

    def add_comment(self, ticket_id: int, employee_id: int, text: str) -> int:
        """Добавляет комментарий к обращению. Возвращает id комментария."""
        text = self._require_text(text, "Текст комментария не может быть пустым.")
        self.db.get_ticket(ticket_id)
        self.db.get_employee(employee_id)
        return self.db.add_comment(ticket_id, employee_id, text)

    def list_tickets(self, status: Optional[str] = None,
                     category: Optional[str] = None,
                     assignee_id: Optional[int] = None) -> list:
        """Возвращает обращения с фильтрами.

        assignee_id=0 означает "без ответственного".
        """
        if status is not None:
            self._require_status(status)
        if category is not None:
            self._require_category(category)
        return self.db.get_tickets(
            status=status, category=category, assignee_id=assignee_id
        )

    def update_ticket(self, ticket: Ticket) -> None:
        """Проверяет поля и обновляет обращение.

        Если статус изменился, проверяется допустимость перехода.
        """
        ticket.author = self._require_text(
            ticket.author, "Автор обращения не может быть пустым."
        )
        ticket.subject = self._require_text(
            ticket.subject, "Тема обращения не может быть пустой."
        )
        ticket.description = self._require_text(
            ticket.description, "Описание обращения не может быть пустым."
        )
        self._require_category(ticket.category)
        self._require_status(ticket.status)

        current = self.db.get_ticket(ticket.id)
        if ticket.status != current.status:
            self._check_transition(current.status, ticket.status)

        self.db.update_ticket(ticket)

    def delete_ticket(self, ticket_id: int) -> None:
        """Удаляет обращение. Если его нет, Database бросит RecordNotFoundError."""
        self.db.delete_ticket(ticket_id)

    # ------------------------------------------------------------------
    #  Статистика
    # ------------------------------------------------------------------
    def status_stats(self) -> dict:
        """Возвращает {статус: количество} для всех 4 статусов (0, если пусто)."""
        raw_stats = self.db.count_by_status()
        return {status: raw_stats.get(status, 0) for status in STATUSES}
