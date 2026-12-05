"""Модели предметной области.
Ответственный: <ur name>, ветка feature/service.
"""

# Статусы: новое, в работе, ожидает ответа, закрыто
# Исключения: ValidationError, DatabaseError,
#             RecordNotFoundError, FileFormatError


class Ticket:
    """Обращение. Поля: id, author, subject, description,
    category, status, created_at, assignee_id."""


class Employee:
    """Сотрудник поддержки. Поля: id, full_name."""


class Comment:
    """Комментарий. Поля: id, ticket_id, employee_id,
    text, created_at."""