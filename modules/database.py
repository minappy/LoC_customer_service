"""Модуль работы с базой данных PostgreSQL.

Участник 1 (ветка feature/database).

Подключение выполняется через psycopg2, параметры берутся из .env
(через python-dotenv). Все SQL-запросы — только параметризованные,
без конкатенации строк.

Исключения (из models.py):
    ValidationError    — неверные данные
    DatabaseError      — БД недоступна или ошибка запроса
    RecordNotFoundError — запись не найдена
    FileFormatError    — файл повреждён
"""

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

# Исключения по заданию живут в models.py (пишет тимлид/участник 2).
# Чтобы модуль database можно было тестировать ещё до появления models.py,
# пробуем импортировать их оттуда, а если файла ещё нет — объявляем локально.
try:
    from modules.models import (
        DatabaseError,
        FileFormatError,
        RecordNotFoundError,
        ValidationError,
    )
except ImportError:
    class ValidationError(Exception):
        """Неверные данные."""

    class DatabaseError(Exception):
        """БД недоступна или ошибка запроса."""

    class RecordNotFoundError(Exception):
        """Запись не найдена."""

    class FileFormatError(Exception):
        """Файл повреждён."""

# Допустимые значения статусов и категорий.
# Держим их в одном месте, чтобы модуль database и service не расходились.
STATUSES = ("новое", "в работе", "ожидает ответа", "закрыто")
CATEGORIES = ("меню", "доставка", "оплата", "приложение", "другое")


class Database:
    """Работа с базой данных loc_support."""

    def __init__(self):
        self.connection = None

    # ------------------------------------------------------------------
    #  Подключение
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
        except psycopg2.Error as exc:
            raise DatabaseError(f"Не удалось подключиться к базе данных: {exc}") from exc
        return self.connection

    def close(self):
        """Закрывает соединение, если оно было открыто."""
        if self.connection is not None:
            try:
                self.connection.close()
            finally:
                self.connection = None

    def _cursor(self):
        """Возвращает курсор с доступом к строке по имени колонки (dict)."""
        if self.connection is None or self.connection.closed:
            self.connect()
        return self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    def _execute(self, query, params=()):
        """Выполняет запрос, при ошибке делает rollback и бросает DatabaseError."""
        cur = self._cursor()
        try:
            cur.execute(query, params)
            return cur
        except psycopg2.Error as exc:
            self._rollback()
            raise DatabaseError(f"Ошибка запроса к базе данных: {exc}") from exc
        finally:
            pass

    def _rollback(self):
        if self.connection is not None and not self.connection.closed:
            try:
                self.connection.rollback()
            except psycopg2.Error:
                pass

    def commit(self):
        """Применяет транзакцию. rollback при ошибке и бросок DatabaseError."""
        try:
            self.connection.commit()
        except psycopg2.Error as exc:
            self._rollback()
            raise DatabaseError(f"Не удалось сохранить изменения: {exc}") from exc

    def _ticket_from_row(self, row):
        """Преобразует строку из БД в обычный словарь / объект Ticket."""
        if row is None:
            return None
        # Модуль models.py (у участника 2) определяет класс Ticket.
        # Здесь не импортируем его жёстко, чтобы не зависеть от порядка.
        # Возвращаем dict с теми же ключами, которые ждёт service.
        return {
            "id": row["id"],
            "author": row["author"],
            "subject": row["subject"],
            "description": row["description"],
            "category": row["category"],
            "status": row["status"],
            "created_at": row["created_at"],
            "assignee_id": row["assignee_id"],
        }

    # ------------------------------------------------------------------
    #  CRUD по обращениям (tickets)
    # ------------------------------------------------------------------
    def add_ticket(self, ticket):
        """Добавляет обращение. ticket — объект с атрибутами author, subject,
        description, category, status. Возвращает id созданной записи."""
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
        query = """
            INSERT INTO tickets (author, subject, description, category, status, assignee_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """
        cur = self._execute(
            query,
            (
                ticket.author,
                ticket.subject,
                ticket.description,
                ticket.category,
                ticket.status,
                ticket.assignee_id,
            ),
        )
        row = cur.fetchone()
        self.commit()
        return row["id"]

    def get_ticket(self, ticket_id):
        """Возвращает обращение по id или бросает RecordNotFoundError."""
        cur = self._execute(
            "SELECT * FROM tickets WHERE id = %s",
            (ticket_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise RecordNotFoundError(f"Обращение с id {ticket_id} не найдено.")
        return self._ticket_from_row(row)

    def get_tickets(self, status=None, category=None, assignee_id=None):
        """Возвращает список обращений. Фильтры можно комбинировать.

        Фильтр по assignee_id=0 специально обрабатывается, как "без
        ответственного", т.к. в БД там NULL.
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
            if int(assignee_id) == 0:
                query += " AND assignee_id IS NULL"
            else:
                query += " AND assignee_id = %s"
                params.append(assignee_id)
        query += " ORDER BY created_at DESC, id DESC"
        cur = self._execute(query, tuple(params))
        return [self._ticket_from_row(r) for r in cur.fetchall()]

    def update_ticket(self, ticket):
        """Обновляет обращение (по ticket.id). Бросает RecordNotFoundError, если
        записи нет. Обновляются subject, description, category, status,
        assignee_id."""
        self.get_ticket(ticket.id)  # проверит существование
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
        query = """
            UPDATE tickets
            SET subject = %s, description = %s, category = %s,
                status = %s, assignee_id = %s
            WHERE id = %s
        """
        self._execute(
            query,
            (
                ticket.subject,
                ticket.description,
                ticket.category,
                ticket.status,
                ticket.assignee_id,
                ticket.id,
            ),
        )
        self.commit()

    def delete_ticket(self, ticket_id):
        """Удаляет обращение по id. Бросает RecordNotFoundError, если записи нет.
        Комментарии удаляются каскадно (ON DELETE CASCADE)."""
        self.get_ticket(ticket_id)
        self._execute("DELETE FROM tickets WHERE id = %s", (ticket_id,))
        self.commit()

    # ------------------------------------------------------------------
    #  Сотрудники
    # ------------------------------------------------------------------
    def add_employee(self, name):
        """Добавляет сотрудника и возвращает его id."""
        if not name or not str(name).strip():
            raise ValidationError("Имя сотрудника не может быть пустым.")
        cur = self._execute(
            "INSERT INTO employees (name) VALUES (%s) RETURNING id",
            (str(name).strip(),),
        )
        row = cur.fetchone()
        self.commit()
        return row["id"]

    def get_employees(self):
        """Возвращает список всех сотрудников."""
        cur = self._execute("SELECT * FROM employees ORDER BY id")
        return [dict(r) for r in cur.fetchall()]

    def get_employee(self, employee_id):
        """Возвращает сотрудника по id или бросает RecordNotFoundError."""
        cur = self._execute(
            "SELECT * FROM employees WHERE id = %s",
            (employee_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise RecordNotFoundError(
                f"Сотрудник с id {employee_id} не найден."
            )
        return dict(row)

    # ------------------------------------------------------------------
    #  Комментарии
    # ------------------------------------------------------------------
    def add_comment(self, ticket_id, employee_id, text):
        """Добавляет комментарий к обращению. Проверяет, что обращение и
        сотрудник существуют. Возвращает id комментария."""
        self.get_ticket(ticket_id)  # обращение должно существовать
        self.get_employee(employee_id)  # сотрудник должен существовать
        if not text or not str(text).strip():
            raise ValidationError("Текст комментария не может быть пустым.")
        cur = self._execute(
            """INSERT INTO comments (ticket_id, employee_id, text)
               VALUES (%s, %s, %s) RETURNING id""",
            (ticket_id, employee_id, str(text).strip()),
        )
        row = cur.fetchone()
        self.commit()
        return row["id"]

    def get_comments(self, ticket_id):
        """Возвращает комментарии обращения по ticket_id."""
        self.get_ticket(ticket_id)
        cur = self._execute(
            """SELECT c.id, c.ticket_id, c.employee_id, c.text, c.created_at,
                      e.name AS employee_name
               FROM comments c
               LEFT JOIN employees e ON e.id = c.employee_id
               WHERE c.ticket_id = %s
               ORDER BY c.created_at""",
            (ticket_id,),
        )
        return [dict(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------
    #  Статистика
    # ------------------------------------------------------------------
    def count_by_status(self):
        """Возвращает словарь «статус → количество обращений».
        Для статусов без обращений возвращается 0."""
        cur = self._execute(
            "SELECT status, COUNT(*) AS cnt FROM tickets GROUP BY status"
        )
        counts = {row["status"]: row["cnt"] for row in cur.fetchall()}
        return {status: counts.get(status, 0) for status in STATUSES}