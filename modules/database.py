"""Модуль работы с базой данных PostgreSQL.

Подключение через psycopg2, параметры берутся из .env (python-dotenv).
Все SQL-запросы только параметризованные (%s), без f-строк.

Что возвращают методы:
    get_ticket / get_tickets  -> объекты Ticket (modules.models)
    get_employee(s)           -> словари {"id", "name", "created_at"}
    get_comments              -> словари с полем employee_name
    count_by_status           -> словарь {статус: количество}

Соглашение: в get_tickets значение assignee_id=0 означает
"обращения без ответственного" (в БД там NULL).

Исключения (из models.py): ValidationError, DatabaseError,
RecordNotFoundError.
"""

import os

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

from modules.models import (
    CATEGORIES,
    STATUSES,
    DatabaseError,
    RecordNotFoundError,
    Ticket,
    ValidationError,
)

load_dotenv()

class Database:
    """Работа с базой данных loc_support."""

    def __init__(self):
        self.connection = None

    # ------------------------------------------------------------------
    #  Подключение и служебные методы
    # ------------------------------------------------------------------
    def connect(self):
        """Устанавливает соединение с БД. При недоступности бросает DatabaseError."""
        try:
            self.connection = psycopg2.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.getenv("DB_NAME", "loc_support"),
                user=os.getenv("DB_USER", "postgres"),
                password=os.getenv("DB_PASSWORD", ""),
            )
        except (psycopg2.Error, UnicodeDecodeError) as exc:
            # UnicodeDecodeError: на Windows сервер может вернуть текст ошибки
            # в cp1251, и psycopg2 не сможет его декодировать.
            raise DatabaseError(
                "Не удалось подключиться к базе данных. Проверьте, что "
                f"PostgreSQL запущен и данные в .env верные. ({exc})"
            ) from exc
        return self.connection

    def close(self):
        """Закрывает соединение, если оно было открыто."""
        if self.connection is not None:
            try:
                self.connection.close()
            finally:
                self.connection = None

    def _rollback(self):
        if self.connection is not None and not self.connection.closed:
            try:
                self.connection.rollback()
            except psycopg2.Error:
                pass

    def _run(self, query, params=(), fetch=None, write=False):
        """Выполняет параметризованный запрос.

        fetch: None - ничего не возвращать, "one" - одна строка, "all" - все.
        write: True - после запроса сделать commit.
        При ошибке делает rollback и бросает DatabaseError.
        """
        if self.connection is None or self.connection.closed:
            self.connect()
        try:
            with self.connection.cursor(
                cursor_factory=psycopg2.extras.RealDictCursor
            ) as cur:
                cur.execute(query, params)
                result = None
                if fetch == "one":
                    result = cur.fetchone()
                elif fetch == "all":
                    result = cur.fetchall()
            if write:
                self.connection.commit()
            return result
        except psycopg2.Error as exc:
            self._rollback()
            raise DatabaseError(f"Ошибка запроса к базе данных: {exc}") from exc

    @staticmethod
    def _validate_ticket(ticket):
        """Проверяет данные обращения перед записью в БД."""
        if not ticket.description or not str(ticket.description).strip():
            raise ValidationError("Описание обращения не может быть пустым.")
        if ticket.status not in STATUSES:
            raise ValidationError(
                f"Недопустимый статус '{ticket.status}'. "
                f"Допустимые: {', '.join(STATUSES)}."
            )
        if ticket.category not in CATEGORIES:
            raise ValidationError(
                f"Недопустимая категория '{ticket.category}'. "
                f"Допустимые: {', '.join(CATEGORIES)}."
            )
    # ------------------------------------------------------------------
    #  CRUD по обращениям (tickets)
    # ------------------------------------------------------------------
    def add_ticket(self, ticket):
        """Добавляет обращение (объект Ticket). Возвращает id новой записи."""
        self._validate_ticket(ticket)
        row = self._run(
            """
            INSERT INTO tickets
                (author, subject, description, category, status, assignee_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                ticket.author,
                ticket.subject,
                ticket.description,
                ticket.category,
                ticket.status,
                ticket.assignee_id,
            ),
            fetch="one",
            write=True,
        )
        return row["id"]

    def get_ticket(self, ticket_id):
        """Возвращает Ticket по id или бросает RecordNotFoundError."""
        row = self._run(
            "SELECT * FROM tickets WHERE id = %s", (ticket_id,), fetch="one"
        )
        if row is None:
            raise RecordNotFoundError(f"Обращение с id {ticket_id} не найдено.")
        return Ticket.from_row(row)

    def get_tickets(self, status=None, category=None, assignee_id=None):
        """Возвращает список Ticket. Фильтры можно комбинировать.

        assignee_id=0 означает "без ответственного" (assignee_id IS NULL).
        """
        query = "SELECT * FROM tickets WHERE 1 = 1"
        params = []
        if status is not None:
            query += " AND status = %s"
            params.append(status)
        if category is not None:
            query += " AND category = %s"
            params.append(category)
        if assignee_id is not None:
            try:
                assignee_id = int(assignee_id)
            except (TypeError, ValueError):
                raise ValidationError("id ответственного должен быть числом.")
            if assignee_id == 0:
                query += " AND assignee_id IS NULL"
            else:
                query += " AND assignee_id = %s"
                params.append(assignee_id)
        query += " ORDER BY created_at DESC, id DESC"
        rows = self._run(query, tuple(params), fetch="all")
        return [Ticket.from_row(r) for r in rows]

    def update_ticket(self, ticket):
        """Обновляет обращение по ticket.id. Если записи нет - RecordNotFoundError.

        Обновляются: subject, description, category, status, assignee_id.
        """
        self._validate_ticket(ticket)
        self.get_ticket(ticket.id)  # проверка существования
        self._run(
            """
            UPDATE tickets
            SET subject = %s, description = %s, category = %s,
                status = %s, assignee_id = %s
            WHERE id = %s
            """,
            (
                ticket.subject,
                ticket.description,
                ticket.category,
                ticket.status,
                ticket.assignee_id,
                ticket.id,
            ),
            write=True,
        )

    def delete_ticket(self, ticket_id):
        """Удаляет обращение. Комментарии удаляются каскадно."""
        self.get_ticket(ticket_id)  # если нет - RecordNotFoundError
        self._run("DELETE FROM tickets WHERE id = %s", (ticket_id,), write=True)

    # ------------------------------------------------------------------
    #  Сотрудники
    # ------------------------------------------------------------------
    def add_employee(self, name):
        """Добавляет сотрудника и возвращает его id."""
        if not name or not str(name).strip():
            raise ValidationError("Имя сотрудника не может быть пустым.")
        row = self._run(
            "INSERT INTO employees (name) VALUES (%s) RETURNING id",
            (str(name).strip(),),
            fetch="one",
            write=True,
        )
        return row["id"]

    def get_employees(self):
        """Возвращает список всех сотрудников (словари)."""
        rows = self._run("SELECT * FROM employees ORDER BY id", fetch="all")
        return [dict(r) for r in rows]

    def get_employee(self, employee_id):
        """Возвращает сотрудника по id или бросает RecordNotFoundError."""
        row = self._run(
            "SELECT * FROM employees WHERE id = %s", (employee_id,), fetch="one"
        )
        if row is None:
            raise RecordNotFoundError(f"Сотрудник с id {employee_id} не найден.")
        return dict(row)

    # ------------------------------------------------------------------
    #  Комментарии
    # ------------------------------------------------------------------
    def add_comment(self, ticket_id, employee_id, text):
        """Добавляет комментарий. Возвращает id комментария."""
        if not text or not str(text).strip():
            raise ValidationError("Текст комментария не может быть пустым.")
        self.get_ticket(ticket_id)       # обращение должно существовать
        self.get_employee(employee_id)   # сотрудник должен существовать
        row = self._run(
            """
            INSERT INTO comments (ticket_id, employee_id, text)
            VALUES (%s, %s, %s) RETURNING id
            """,
            (ticket_id, employee_id, str(text).strip()),
            fetch="one",
            write=True,
        )
        return row["id"]

    def get_comments(self, ticket_id):
        """Возвращает комментарии обращения (словари с employee_name)."""
        self.get_ticket(ticket_id)
        rows = self._run(
            """
            SELECT c.id, c.ticket_id, c.employee_id, c.text, c.created_at,
                   e.name AS employee_name
            FROM comments c
            LEFT JOIN employees e ON e.id = c.employee_id
            WHERE c.ticket_id = %s
            ORDER BY c.created_at, c.id
            """,
            (ticket_id,),
            fetch="all",
        )
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    #  Статистика
    # ------------------------------------------------------------------
    def count_by_status(self):
        """Возвращает {статус: количество}. Для пустых статусов - 0."""
        rows = self._run(
            "SELECT status, COUNT(*) AS cnt FROM tickets GROUP BY status",
            fetch="all",
        )
        counts = {r["status"]: r["cnt"] for r in rows}
        return {status: counts.get(status, 0) for status in STATUSES}
