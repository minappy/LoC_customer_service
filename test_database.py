"""Тестовый скрипт для базы данных (участник 1).

Запуск:  python test_database.py
Скрипт НЕ является частью production-кода (вне main.py): он добавляет,
читает, меняет и удаляет тестовую запись, чтобы проверить работу модуля
database без участия меню.

Для работы нужно:
  1. Создать БД:        CREATE DATABASE loc_support;
  2. Применить схему:   psql -U postgres -d loc_support -f schema.sql
  3. Вписать доступы в .env (см. .env.example)
"""

from modules.database import Database

# Исключения из models.py (тимлид/участник 2). Пока файла нет,
# берём их из database.py (там есть локальные заглушки) либо объявляем сами.
try:
    from modules.models import DatabaseError, RecordNotFoundError, ValidationError
except ImportError:
    from modules.database import DatabaseError, RecordNotFoundError, ValidationError


def make_ticket():
    """Простое обращение для теста (объект без привязки к models.py ->
    здесь используем dict-подобный объект SimpleNamespace)."""
    from types import SimpleNamespace
    return SimpleNamespace(
        author="tester@example.com",
        subject="Тестовое обращение",
        description="Описание тестового обращения.",
        category="другое",
        status="новое",
        assignee_id=None,
    )


def main():
    db = Database()
    try:
        db.connect()
    except DatabaseError as exc:
        print("[ОШИБКА] Не удалось подключиться к БД:", exc)
        print("Проверьте, что PostgreSQL запущен и доступы в .env верные.")
        return

    print("Соединение с БД установлено.")

    # 1. Добавление сотрудников (если их ещё нет в schema).
    try:
        emp_id = db.add_employee("Тестовый Сотрудник")
        print(f"[OK] Добавлен сотрудник с id={emp_id}")
    except Exception as exc:
        print(f"[!] add_employee: {exc}")

    try:
        ticket = make_ticket()
        new_id = db.add_ticket(ticket)
        print(f"[OK] Создано обращение с id={new_id}")

        got = db.get_ticket(new_id)
        print(f"[OK] Прочитано обращение: {got['subject']!r} ({got['status']})")

        got.subject = "Изменённая тема"
        got.description = "Новое описание."
        got.status = "в работе"
        db.update_ticket(got)
        updated = db.get_ticket(new_id)
        print(f"[OK] Обновлено: {updated['subject']!r} ({updated['status']})")

        tickets = db.get_tickets(status="в работе")
        print(f"[OK] Фильтр по статусу 'в работе': {len(tickets)} записей.")

        db.delete_ticket(new_id)
        print("[OK] Обращение удалено.")

        # Проверка RecordNotFoundError.
        try:
            db.get_ticket(new_id)
            print("[!] ОЖИДАЛОСЬ RecordNotFoundError, но запись читается.")
        except RecordNotFoundError:
            print("[OK] RecordNotFoundError сработал корректно.")

    except (DatabaseError, ValidationError) as exc:
        print("[ОШИБКА] Во время CRUD-теста:", exc)

    # 3. Статистика по статусам.
    stats = db.count_by_status()
    print("[OK] Статистика по статусам:", stats)

    db.close()
    print("\nТест завершён.")


if __name__ == "__main__":
    main()