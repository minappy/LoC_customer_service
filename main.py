"""Единственная точка входа. Запуск: python main.py
Ответсенный: Акконен Елена, ветка main"""

import sys

from modules.database import Database
from modules.file_manager import FileManager
from modules.menu_ui import ConsoleUI
from modules.models import DatabaseError
from modules.service import TicketService

def main() -> None:
    db = Database()
    try:
        db.connect()
    except DatabaseError as exc:
        print(f"[Ошибка базы данных]: {exc}")
        sys.exit(1)

    try:
        ConsoleUI(TicketService(db), FileManager()).run()
    finally:
        db.close()

if __name__ == "__main__":
    main()