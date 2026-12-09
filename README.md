# LoC Customer Service

Консольная система регистрации обращений в службу поддержки малого бизнеса **Love of Cooking**: ресторана домашней кухни. У ресторана есть мобильное приложение, где клиенты смотрят меню, наличие и цены блюд, оформляют доставку и получают уведомления о скидках и сезонном меню. Система помогает сотрудникам принимать обращения клиентов и отслеживать их обработку.

## Возможности

- создание обращения: автор, тема, описание (обязательно), категория, дата создания;
- статусы: `новое`, `в работе`, `ожидает ответа`, `закрыто` с проверкой допустимых переходов;
- назначение ответственного сотрудника и комментарии к обращению;
- просмотр обращений с фильтрами по статусу, категории и ответственному;
- изменение и удаление обращений;
- импорт обращений из CSV и JSON;
- статистика по статусам и сохранение отчёта в TXT или JSON.

## Команда и роли

| Участник | Роль | Ветка | Основные функции |
|---|---|---|---|
| Акконен Елена | Тимлид | `main` | архитектура, `models.py`, `main.py`, слияние веток, README, презентация |
| Канашина Ксения | Разработчик БД | `feature/database` | `schema.sql`, `modules/database.py` |
| Алферова Евгения | Разработчик логики | `feature/service` | `modules/service.py` |
| Баёва Татьяна | UI / тестировщик | `feature/ui` | `modules/menu_ui.py`, `modules/file_manager.py`, файлы в `data/` |

## Технологии

- Python 3.10+
- PostgreSQL
- `psycopg2-binary`: драйвер PostgreSQL
- `python-dotenv`: чтение настроек БД из файла `.env`
- стандартные модули: `csv`, `json`, `os`, `datetime`

## Структура репозитория

```
LoC_customer_service/
├── README.md
├── requirements.txt         # зависимости
├── .env.example             # шаблон настроек БД
├── .gitignore
├── main.py                  # единственная точка входа
├── schema.sql               # схема БД и тестовые данные
├── modules/
│   ├── models.py            # модели, константы, исключения
│   ├── database.py          # работа с PostgreSQL
│   ├── service.py           # бизнес-логика
│   ├── file_manager.py      # чтение файлов и отчёты
│   └── menu_ui.py           # консольное меню
├── data/                    # тестовые данные
└── reports/                 # сохранённые отчёты
```

## Установка и запуск

### 1. Клонирование

```bash
git clone https://github.com/minappy/LoC_customer_service.git
cd LoC_customer_service
```

### 2. Виртуальное окружение

```bash
python -m venv .venv
```

Активация:

```bash
# Windows (PowerShell)
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Зависимости

```bash
pip install -r requirements.txt
```

### 4. PostgreSQL

Установите PostgreSQL и создайте базу данных со схемой.

**Windows (PowerShell).** Номер версии в пути замените на свой:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -c "CREATE DATABASE loc_support;"
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -d loc_support -f schema.sql
```

**macOS / Linux:**

```bash
psql -U postgres -c "CREATE DATABASE loc_support;"
psql -U postgres -d loc_support -f schema.sql
```

> Внимание: `schema.sql` начинается с `DROP TABLE`. Повторный запуск удаляет все данные и создаёт таблицы заново с тестовыми записями.


### 5. Настройка подключения

Скопируйте шаблон и впишите пароль от вашего PostgreSQL:

```bash
copy .env.example .env      # Windows
cp .env.example .env        # macOS / Linux
```

Содержимое `.env`:

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=loc_support
DB_USER=postgres
DB_PASSWORD=ваш_пароль
```

Файл `.env` добавлен в `.gitignore` и не попадает в репозиторий. Пароль нельзя хранить в коде.

### 6. Запуск

```bash
python main.py
```




