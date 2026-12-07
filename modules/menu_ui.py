"""Консольное меню и проверка ввода.
Ответственный: Баёва Татьяна, ветка feature/ui.
"""

from modules.models import (
    CATEGORIES,
    STATUSES,
    DatabaseError,
    FileFormatError,
    RecordNotFoundError,
    ValidationError,
)


class ConsoleUI:
    """Текстовый интерфейс службы поддержки Love of Cooking."""

    def __init__(self, service, file_manager):
        self.service = service
        self.file_manager = file_manager

    # ------------------------------------------------------------------
    #  Безопасный ввод данных
    # ------------------------------------------------------------------
    @staticmethod
    def _input_non_empty(prompt: str) -> str:
        """Запрашивает непустую строку (повторяет ввод при пустом значении)."""
        while True:
            value = input(prompt).strip()
            if value:
                return value
            print("Ошибка: значение не может быть пустым. Попробуйте снова.")

    @staticmethod
    def _input_int(prompt: str, allow_empty: bool = False):
        """Запрашивает целое положительное число (или None, если разрешён пустой ввод)."""
        while True:
            raw = input(prompt).strip()
            if allow_empty and raw == "":
                return None
            if raw.isdigit():
                return int(raw)
            print("Ошибка: введите корректное целое число.")

    @staticmethod
    def _input_choice(prompt: str, options: tuple | list, allow_empty: bool = False):
        """Позволяет выбрать значение из пронумерованного списка или ввести текстом."""
        options_list = list(options)
        for idx, option in enumerate(options_list, start=1):
            print(f"  {idx}. {option}")

        while True:
            raw = input(prompt).strip().lower()
            if allow_empty and raw == "":
                return None
            if raw.isdigit():
                num = int(raw)
                if 1 <= num <= len(options_list):
                    return options_list[num - 1]
            for option in options_list:
                if raw == option.lower():
                    return option
            print("Ошибка: выберите номер из списка или введите точное название.")

    # ------------------------------------------------------------------
    #  Вспомогательный вывод
    # ------------------------------------------------------------------
    def _print_employees(self) -> None:
        """Выводит список сотрудников (если метод доступен в БД)."""
        db = getattr(self.service, "db", None)
        if db is not None and hasattr(db, "get_employees"):
            employees = db.get_employees()
            if employees:
                print("\nДоступные сотрудники:")
                for emp in employees:
                    print(f"  ID {emp['id']}: {emp['name']}")
                return
        print("\nПодсказка по ID сотрудников: 1 — Иван Петров, 2 — Мария Смирнова, 3 — Сергей Волков.")

    @staticmethod
    def _print_tickets(tickets: list) -> None:
        """Красиво печатает список обращений."""
        if not tickets:
            print("\nОбращения по заданным условиям не найдены.")
            return

        print("\n" + "=" * 95)
        print(f"{'ID':<4} | {'Статус':<15} | {'Категория':<12} | {'Отв. ID':<7} | {'Автор':<20} | {'Тема'}")
        print("-" * 95)
        for t in tickets:
            assignee = str(t.assignee_id) if t.assignee_id is not None else "нет"
            author = (t.author[:17] + "...") if len(t.author) > 20 else t.author
            subject = (t.subject[:25] + "...") if len(t.subject) > 28 else t.subject
            print(
                f"{t.id:<4} | {t.status:<15} | {t.category:<12} | "
                f"{assignee:<7} | {author:<20} | {subject}"
            )
        print("=" * 95)
        print(f"Всего показано записей: {len(tickets)}")

    # ------------------------------------------------------------------
    #  Пункты меню (действия)
    # ------------------------------------------------------------------
    def _action_list_tickets(self) -> None:
        """1. Просмотр списка обращений с фильтрацией."""
        print("\n--- Просмотр обращений ---")
        print("Фильтр по статусу (нажмите Enter, чтобы пропустить):")
        status = self._input_choice("Выберите статус: ", STATUSES, allow_empty=True)

        print("Фильтр по категории (нажмите Enter, чтобы пропустить):")
        category = self._input_choice("Выберите категорию: ", CATEGORIES, allow_empty=True)

        print("Фильтр по ID сотрудника (0 — без ответственного, Enter — все):")
        assignee_id = self._input_int("Введите ID сотрудника: ", allow_empty=True)

        tickets = self.service.list_tickets(
            status=status, category=category, assignee_id=assignee_id
        )
        self._print_tickets(tickets)

    def _action_show_ticket_details(self) -> None:
        """2. Подробный просмотр одного обращения и комментариев к нему."""
        print("\n--- Детали обращения ---")
        ticket_id = self._input_int("Введите ID обращения: ")
        db = getattr(self.service, "db", None)
        if db is None:
            print("Ошибка: нет доступа к базе данных.")
            return

        ticket = db.get_ticket(ticket_id)
        created = (
            ticket.created_at.strftime("%Y-%m-%d %H:%M")
            if hasattr(ticket.created_at, "strftime")
            else str(ticket.created_at)
        )
        print("\n" + "-" * 60)
        print(f"Обращение #{ticket.id}")
        print(f"Автор:       {ticket.author}")
        print(f"Тема:        {ticket.subject}")
        print(f"Категория:   {ticket.category}")
        print(f"Статус:      {ticket.status}")
        print(f"Ответств.ID: {ticket.assignee_id if ticket.assignee_id else 'не назначен'}")
        print(f"Создано:     {created}")
        print(f"Описание:\n  {ticket.description}")
        print("-" * 60)

        if hasattr(db, "get_comments"):
            comments = db.get_comments(ticket_id)
            if comments:
                print("Комментарии:")
                for c in comments:
                    emp_name = c.get("employee_name", f"Сотрудник #{c.get('employee_id')}")
                    c_time = (
                        c["created_at"].strftime("%Y-%m-%d %H:%M")
                        if hasattr(c.get("created_at"), "strftime")
                        else str(c.get("created_at", ""))
                    )
                    print(f"  [{c_time}] {emp_name}: {c['text']}")
            else:
                print("Комментариев пока нет.")

    def _action_create_ticket(self) -> None:
        """3. Создание нового обращения."""
        print("\n--- Создание нового обращения ---")
        author = self._input_non_empty("Автор (email или имя клиента): ")
        subject = self._input_non_empty("Тема обращения: ")
        description = self._input_non_empty("Подробное описание проблемы: ")
        print("Выберите категорию:")
        category = self._input_choice("Категория: ", CATEGORIES)

        new_id = self.service.create_ticket(author, subject, description, category)
        print(f"\nУспешно! Создано обращение с ID = {new_id} (статус: 'новое').")

    def _action_change_status(self) -> None:
        """4. Смена статуса обращения."""
        print("\n--- Изменение статуса обращения ---")
        ticket_id = self._input_int("Введите ID обращения: ")
        print("Доступные статусы:")
        new_status = self._input_choice("Новый статус: ", STATUSES)

        self.service.change_status(ticket_id, new_status)
        print(f"\nУспешно! Статус обращения #{ticket_id} изменён на '{new_status}'.")

    def _action_assign_employee(self) -> None:
        """5. Назначение ответственного сотрудника."""
        print("\n--- Назначение ответственного ---")
        ticket_id = self._input_int("Введите ID обращения: ")
        self._print_employees()
        employee_id = self._input_int("Введите ID сотрудника: ")

        self.service.assign(ticket_id, employee_id)
        print(f"\nУспешно! Обращение #{ticket_id} назначено сотруднику ID {employee_id}.")

    def _action_add_comment(self) -> None:
        """6. Добавление комментария к обращению."""
        print("\n--- Добавление комментария ---")
        ticket_id = self._input_int("Введите ID обращения: ")
        self._print_employees()
        employee_id = self._input_int("Введите ID сотрудника (автора комментария): ")
        text = self._input_non_empty("Текст комментария: ")

        comment_id = self.service.add_comment(ticket_id, employee_id, text)
        print(f"\nУспешно! Комментарий #{comment_id} добавлен к обращению #{ticket_id}.")

    def _action_delete_ticket(self) -> None:
        """7. Удаление обращения."""
        print("\n--- Удаление обращения ---")
        ticket_id = self._input_int("Введите ID обращения для удаления: ")
        confirm = input(f"Вы уверены, что хотите удалить обращение #{ticket_id}? (д/н): ").strip().lower()
        if confirm not in ("д", "да", "y", "yes"):
            print("Удаление отменено.")
            return

        self.service.delete_ticket(ticket_id)
        print(f"\nУспешно! Обращение #{ticket_id} удалено.")

    def _action_import_file(self) -> None:
        """8. Импорт обращений из CSV или JSON файла."""
        print("\n--- Импорт обращений из файла (CSV / JSON) ---")
        print("Примеры путей: data/tickets_sample.json или data/tickets_sample.csv")
        path = self._input_non_empty("Введите путь к файлу: ")

        records = self.file_manager.read_tickets(path)
        imported = 0
        errors = []

        for idx, rec in enumerate(records, start=1):
            try:
                self.service.create_ticket(
                    author=rec["author"],
                    subject=rec["subject"],
                    description=rec["description"],
                    category=rec["category"],
                )
                imported += 1
            except ValidationError as exc:
                errors.append(f"Запись №{idx} ('{rec.get('subject', '')}'): {exc}")
                print(f"\nИмпорт завершён. Успешно добавлено обращений: {imported} из {len(records)}.")
                if errors:
                    print("Не удалось загрузить следующие записи:")
                for err in errors:
                    print(f"  - {err}")

                def _action_stats_and_report(self) -> None:
                    """9. Просмотр статистики и сохранение отчёта в папку reports/."""

                print("\n--- Статистика по статусам ---")
                stats = self.service.status_stats()
                total = 0
                for status, count in stats.items():
                    print(f"  {status:<16}: {count}")
                total += count
                print(f"  {'ВСЕГО':<16}: {total}")
                save = input("\nСохранить отчёт в файл? (д/н): ").strip().lower()
                if save in ("д", "да", "y", "yes"):
                    raw_path = input(
                        "Введите имя файла (Enter для 'reports/status_report.txt', можно указать .json): "
                    ).strip()
                saved_path = self.file_manager.save_report(
                    stats, raw_path or "reports/status_report.txt"
                )
                print(f"Отчёт успешно сохранён: {saved_path}")

                # ------------------------------------------------------------------
                #  Главный цикл программы
                # ------------------------------------------------------------------
                def run(self) -> None:
                    """Запускает главное меню приложения."""

                actions = {
                    "1": ("Список обращений (с фильтрами)", self._action_list_tickets),
                    "2": ("Просмотреть обращение и комментарии", self._action_show_ticket_details),
                    "3": ("Создать новое обращение", self._action_create_ticket),
                    "4": ("Изменить статус обращения", self._action_change_status),
                    "5": ("Назначить ответственного сотрудника", self._action_assign_employee),
                    "6": ("Добавить комментарий к обращению", self._action_add_comment),
                    "7": ("Удалить обращение", self._action_delete_ticket),
                    "8": ("Импортировать обращения из файла (CSV/JSON)", self._action_import_file),
                    "9": ("Статистика и выгрузка отчёта", self._action_stats_and_report),
                }
                print("\nДобро пожаловать в систему службы поддержки Love of Cooking!")
                while True:
                    print("\n================ ГЛАВНОЕ МЕНЮ ================")
                for key, (title, _) in actions.items():
                    print(f"  {key}. {title}")
                print("  0. Выход")
                print("==============================================")
                choice = input("Выберите пункт меню: ").strip()
                if choice == "0":
                    print("Завершение работы. До свидания!")
                break
                action_entry = actions.get(choice)
                if action_entry is None:
                    print("Ошибка: нет такого пункта меню. Введите цифру от 0 до 9.")
                continue
                _, handler = action_entry
                try:
                    handler()
                except ValidationError as exc:
                        print(f"\n[Ошибка проверки данных]: {exc}")
                except RecordNotFoundError as exc:
                    print(f"\n[Запись не найдена]: {exc}")
                except FileFormatError as exc:
                    print(f"\n[Ошибка файла]: {exc}")
                except DatabaseError as exc:
                    print(f"\n[Ошибка базы данных]: {exc}")
                except KeyboardInterrupt:
                    print("\nОперация прервана пользователем.")