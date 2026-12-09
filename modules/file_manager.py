"""Чтение данных из файла и сохранение отчёта.
Ответственный: Баёва Татьяна, ветка feature/ui.
"""

import csv
import json
import os
from datetime import datetime

from modules.models import FileFormatError


class FileManager:
    """Класс для импорта обращений из CSV/JSON и сохранения отчётов."""

    REQUIRED_FIELDS = ("author", "subject", "description", "category")

    def read_tickets(self, path: str) -> list[dict]:
        """Читает обращения из файла CSV или JSON и возвращает список словарей."""
        if not path or not str(path).strip():
            raise FileFormatError("Путь к файлу не может быть пустым.")

        path = str(path).strip().strip('"').strip("'")

        if not os.path.exists(path):
            raise FileFormatError(f"Файл не найден: {path}")

        if not os.path.isfile(path):
            raise FileFormatError(f"Указанный путь не является файлом: {path}")

        ext = os.path.splitext(path)[1].lower()

        if ext == ".json":
            raw_items = self._read_json(path)
        elif ext == ".csv":
            raw_items = self._read_csv(path)
        else:
            raise FileFormatError(
                f"Неподдерживаемый формат файла '{ext}'. Ожидается .csv или .json."
            )

        return self._normalize_records(raw_items)

    def _read_json(self, path: str) -> list:
        """Считывает список объектов из JSON-файла."""
        try:
            with open(path, mode="r", encoding="utf-8") as f:
                data = json.load(f)
        except UnicodeDecodeError as exc:
            raise FileFormatError(
                "Ошибка кодировки JSON-файла. Сохраните файл в UTF-8."
            ) from exc
        except json.JSONDecodeError as exc:
            raise FileFormatError(
                f"JSON-файл повреждён (ошибка синтаксиса на строке {exc.lineno}): {exc.msg}"
            ) from exc
        except OSError as exc:
            raise FileFormatError(f"Не удалось прочитать файл: {exc}") from exc

        if not isinstance(data, list):
            raise FileFormatError(
                "Неверная структура JSON: корневым элементом должен быть список [...] обращений."
            )
        return data

    def _read_csv(self, path: str) -> list:
        """Считывает строки из CSV-файла в виде словарей."""
        try:
            with open(path, mode="r", encoding="utf-8-sig", newline="") as f:
                sample = f.read(2048)
                f.seek(0)
                if not sample.strip():
                    raise FileFormatError("CSV-файл пуст.")

                # Определяем разделитель (, или ;) автоматически
                delimiter = ";" if sample.count(";") > sample.count(",") else ","
                reader = csv.DictReader(f, delimiter=delimiter)

                if not reader.fieldnames:
                    raise FileFormatError("В CSV-файле отсутствуют заголовки колонок.")

                return list(reader)
        except UnicodeDecodeError as exc:
            raise FileFormatError(
                "Ошибка кодировки CSV-файла. Сохраните файл в UTF-8."
            ) from exc
        except csv.Error as exc:
            raise FileFormatError(f"CSV-файл повреждён: {exc}") from exc
        except OSError as exc:
            raise FileFormatError(f"Не удалось прочитать файл: {exc}") from exc

    def _normalize_records(self, raw_items: list) -> list[dict]:
        """Проверяет наличие всех обязательных полей в каждой записи."""
        if not raw_items:
            raise FileFormatError("Файл не содержит ни одной записи для импорта.")

        tickets_data = []
        for idx, item in enumerate(raw_items, start=1):
            if not isinstance(item, dict):
                raise FileFormatError(
                    f"Запись №{idx} имеет неверный формат (ожидался словарь/объект)."
                )

            # Приводим ключи к нижнему регистру на случай заглавных букв в заголовках
            normalized = {
                str(k).strip().lower(): ("" if v is None else str(v).strip())
                for k, v in item.items()
                if k is not None
            }

            missing = [field for field in self.REQUIRED_FIELDS if field not in normalized]
            if missing:
                raise FileFormatError(
                    f"В записи №{idx} отсутствуют обязательные поля: {', '.join(missing)}."
                )

            tickets_data.append(
                {
                    "author": normalized["author"],
                    "subject": normalized["subject"],
                    "description": normalized["description"],
                    "category": normalized["category"].lower(),
                }
            )

        return tickets_data

    def save_report(self, stats: dict, path: str = "reports/status_report.txt") -> str:
        """Сохраняет отчёт по статистике статусов в папку reports/."""
        if not isinstance(stats, dict):
            raise FileFormatError("Неверный формат данных статистики для отчёта.")

        if not path or not str(path).strip():
            path = "reports/status_report.txt"
        else:
            path = str(path).strip().strip('"').strip("'")

        # Если пользователь ввёл только имя файла без папки, кладем в reports/
        if not os.path.dirname(path):
            path = os.path.join("reports", path)

        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)

        total = sum(int(count) for count in stats.values())
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ext = os.path.splitext(path)[1].lower()

        try:
            if ext == ".json":
                report_payload = {
                    "generated_at": timestamp,
                    "total_tickets": total,
                    "by_status": stats,
                }
                with open(path, mode="w", encoding="utf-8") as f:
                    json.dump(report_payload, f, ensure_ascii=False, indent=2)
            else:
                lines = [
                    "==========================================",
                    "  ОТЧЁТ СЛУЖБЫ ПОДДЕРЖКИ LOVE OF COOKING  ",
                    "==========================================",
                    f"Дата формирования: {timestamp}",
                    "------------------------------------------",
                    "Количество обращений по статусам:",
                ]
                for status, count in stats.items():
                    lines.append(f"  - {status:<16}: {count}")
                lines.extend(
                    [
                        "------------------------------------------",
                        f"Всего обращений: {total}",
                        "==========================================",
                    ]
                )
                with open(path, mode="w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
        except OSError as exc:
            raise FileFormatError(f"Не удалось сохранить отчёт в '{path}': {exc}") from exc

        return os.path.abspath(path)
