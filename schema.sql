\encoding UTF8
-- =====================================================================
--  Love of Cooking — служба поддержки. Схема базы данных loc_support
--  Участник 1 (БД): ветка feature/database
--
--  Применение:  psql -U postgres -d loc_support -f schema.sql
-- =====================================================================

-- Чтобы скрипт можно было безопасно запускать повторно, удаляем таблицы,
-- если они уже существуют. Порядок важен: сначала зависимые (comments),
-- затем tickets, затем employees.
DROP TABLE IF EXISTS comments;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS employees;

-- ---------------------------------------------------------------------
--  Справочник сотрудников службы поддержки
-- ---------------------------------------------------------------------
CREATE TABLE employees (
    id         SERIAL PRIMARY KEY,
    name       TEXT        NOT NULL,
    created_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
--  Обращения (тикеты)
--  author      — автор обращения (учётная запись клиента в приложении)
--  assignee_id — ответственный сотрудник (внешний ключ на employees)
-- ---------------------------------------------------------------------
CREATE TABLE tickets (
    id          SERIAL PRIMARY KEY,
    author      TEXT        NOT NULL,
    subject     TEXT        NOT NULL,
    description TEXT        NOT NULL
                CHECK (length(trim(description)) > 0),  -- описание обязательно
    category    TEXT        NOT NULL
                CHECK (category IN ('меню', 'доставка', 'оплата', 'приложение', 'другое')),
    status      TEXT        NOT NULL DEFAULT 'новое'
                CHECK (status IN ('новое', 'в работе', 'ожидает ответа', 'закрыто')),
    created_at  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    assignee_id INTEGER     REFERENCES employees(id) ON DELETE SET NULL
);

-- ---------------------------------------------------------------------
--  Комментарии к обращению
-- ---------------------------------------------------------------------
CREATE TABLE comments (
    id          SERIAL PRIMARY KEY,
    ticket_id   INTEGER    NOT NULL REFERENCES tickets(id)    ON DELETE CASCADE,
    employee_id INTEGER    NOT NULL REFERENCES employees(id)  ON DELETE CASCADE,
    text        TEXT       NOT NULL,
    created_at  TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Индексы на поля, по которым чаще всего фильтруются обращения
-- и удаляются записи (FOREIGN KEY + WHERE по ним).
CREATE INDEX idx_tickets_status     ON tickets (status);
CREATE INDEX idx_tickets_category   ON tickets (category);
CREATE INDEX idx_tickets_assignee   ON tickets (assignee_id);
CREATE INDEX idx_comments_ticket    ON comments (ticket_id);
CREATE INDEX idx_comments_employee  ON comments (employee_id);

-- =====================================================================
--  Тестовые данные
-- =====================================================================

INSERT INTO employees (name) VALUES
    ('Иван Петров'),
    ('Мария Смирнова'),
    ('Сергей Волков');

INSERT INTO tickets (author, subject, description, category, status, assignee_id) VALUES
    ('user1@example.com', 'Не приходят уведомления о скидках', 'Перестали приходить push-уведомления после обновления приложения.',
        'приложение', 'новое', NULL),
    ('user2@example.com', 'Заказ не доставлен вовремя', 'Заказывал вчера в 18:00, курьер не приехал, деньги списались.',
        'доставка', 'в работе', 1),
    ('user3@example.com', 'Неверная сумма в чеке', 'В чеке указана сумма больше заказанной позиции в меню.',
        'оплата', 'ожидает ответа', 2),
    ('user4@example.com', 'Вопрос по сезонному меню', 'Хотел бы узнать состав нового сезонного блюда.',
        'меню', 'новое', 3),
    ('user2@example.com', 'Приложение вылетает при открытии меню', 'После последнего обновления приложение закрывается само.',
        'приложение', 'закрыто', 1),
    ('user5@example.com', 'Пропал бонус за отзыв', 'Оставил отзыв, но бонусные баллы не начислились.',
        'другое', 'новое', NULL),
    ('user6@example.com', 'Доставка в будний день не работает', 'Не могу оформить доставку на вторник, пишет недоступно.',
        'доставка', 'в работе', 2);

INSERT INTO comments (ticket_id, employee_id, text) VALUES
    (2, 1, 'Связался с курьерской службой, уточняю статус заказа.'),
    (3, 2, 'Запросил историю оплаты у финансового отдела.'),
    (5, 1, 'Ошибка исправлена в версии 2.4.1, попросили клиента обновить приложение.'),
    (2, 3, 'Курьер подтвердил доставку, ожидаем подтверждения клиента.');
