"""Модели предметной области, константы и исключения.
Общий модуль: его импортируют database, service, file_manager и menu_ui.
"""

# Допустимые значения (единый источник для всех модулей)
STATUSES = ("новое", "в работе", "ожидает ответа", "закрыто")
CATEGORIES = ("меню", "доставка", "оплата", "приложение", "другое")

# ---------------------------------------------------------------------
#  Исключения
# ---------------------------------------------------------------------
class ValidationError(Exception):
    """Неверные данные (пустое описание, неверный статус и т.п.)."""

class DatabaseError(Exception):
    """БД недоступна или ошибка запроса."""

class RecordNotFoundError(Exception):
    """Запись не найдена."""

class FileFormatError(Exception):
    """Файл повреждён или имеет неверный формат."""

# ---------------------------------------------------------------------
#  Модели
# ---------------------------------------------------------------------
class Ticket:
    """Обращение в службу поддержки."""

    def __init__(self, author, subject, description, category,
                 status="новое", assignee_id=None, id=None, created_at=None):
        self.id = id
        self.author = author
        self.subject = subject
        self.description = description
        self.category = category
        self.status = status
        self.assignee_id = assignee_id
        self.created_at = created_at

    @classmethod
    def from_row(cls, row):
        """Создаёт Ticket из строки БД (словаря с ключами-колонками)."""
        return cls(
            id=row["id"],
            author=row["author"],
            subject=row["subject"],
            description=row["description"],
            category=row["category"],
            status=row["status"],
            assignee_id=row["assignee_id"],
            created_at=row["created_at"],
        )

    def __repr__(self):
        return (f"Ticket(id={self.id}, subject={self.subject!r}, "
                f"status={self.status!r}, category={self.category!r})")

class Employee:
    """Сотрудник поддержки."""

    def __init__(self, name, id=None, created_at=None):
        self.id = id
        self.name = name
        self.created_at = created_at

    def __repr__(self):
        return f"Employee(id={self.id}, name={self.name!r})"

class Comment:
    """Комментарий к обращению."""

    def __init__(self, ticket_id, employee_id, text, id=None, created_at=None):
        self.id = id
        self.ticket_id = ticket_id
        self.employee_id = employee_id
        self.text = text
        self.created_at = created_at
