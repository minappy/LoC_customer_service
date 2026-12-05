# LoC Customer Service

Консольная система регистрации обращений в службу поддержки ресторана
Love of Cooking (LoC).

Стек: **Python 3.10+**, **PostgreSQL**, **PyCharm**, **GitHub**.

## Структура проекта

```
LoC_customer_service/
├── main.py                  # точка входа (python main.py)
├── schema.sql               # схема БД + тестовые данные
├── requirements.txt         # зависимости
├── .env.example             # пример переменных окружения
├── .gitignore
├── modules/
│   ├── __init__.py
│   ├── models.py            # исключения и модели (тимлид)
│   ├── database.py          # работа с PostgreSQL (участник 1)
│   ├── service.py           # бизнес-логика (участник 2)
│   ├── file_manager.py      # чтение файлов / отчёты (участник 3)
│   └── menu_ui.py           # консольное меню (участник 3)
├── data/                    # тестовые файлы (участник 3)
├── reports/                 # сохраняемые отчёты
└── test_database.py         # тестовый скрипт участника 1 (вне main.py)
```

## Требования

- Python 3.10+
- PostgreSQL, установленный и запущенный
- Git

## 1. Установка PostgreSQL

**Windows**
1. Скачайте установщик с [postgresql.org/download](https://www.postgresql.org/download/) (EDB Installer).
2. Запустите `.exe`.
3. В мастере дойдите до шага задания пароля и **задайте пароль для пользователя `postgres`** — запомните его, он пойдёт в `.env`.
4. Можно поставить галочку `Add PostgreSQL to PATH`, чтобы команда `psql` была доступна из любой папки.
5. Доведите установку до конца. Служба PostgreSQL поднимется автоматически.

**macOS**
```bash
brew install postgresql
brew services start postgresql
```

**Linux (Debian/Ubuntu)**
```bash
sudo apt install postgresql postgresql-contrib
sudo service postgresql start
```

Проверьте установку:
```bash
psql --version
```
Если `psql` не найден — используйте полный путь, например на Windows:
```
C:\Program Files\PostgreSQL\17\bin\psql.exe
```

## 2. Создание базы данных

Подключитесь от суперпользователя:
```bash
psql -U postgres
```
Введите пароль, заданный при установке. Затем внутри `psql` создайте базу:
```sql
CREATE DATABASE loc_support;
\q
```
Либо одной командой:
```bash
psql -U postgres -c "CREATE DATABASE loc_support;"
```

## 3. Применение схемы

Выполните `schema.sql` (создаст таблицы `employees`, `tickets`, `comments`
и наполнит тестовыми данными):
```bash
psql -U postgres -d loc_support -f schema.sql
```
На Windows без PATH:
```
C:\Program Files\PostgreSQL\17\bin\psql.exe -U postgres -d loc_support -f schema.sql
```

## 4. Файл `.env`

Скопируйте шаблон и впишите свои данные:
```bash
copy .env.example .env
```
Содержимое `.env`:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=loc_support
DB_USER=postgres
DB_PASSWORD=ваш_пароль
```
> `.env` содержит пароль — он в `.gitignore` и не должен попадать в репозиторий.

## 5. Зависимости

В виртуальном окружении `.venv` установите:
```bash
pip install -r requirements.txt
```
(`requirements.txt` содержит `psycopg2-binary` и `python-dotenv`.)

## 6. Проверка работы БД (участник 1)

Запустите тестовый скрипт (вне `main.py`):
```bash
python test_database.py
```
Скрипт подключится к БД, добавит/прочитает/изменит/удалит обращение
и выведет статистику по статусам.