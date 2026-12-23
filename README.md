# TelegramParser

Инструмент для выгрузки сообщений из публичных и доступных вам каналов/чатов Telegram в JSON и CSV.

Работает через [Telethon](https://docs.telethon.dev/) по вашему аккаунту (API ID / API Hash с https://my.telegram.org).

## Возможности

- Выгрузка сообщений из одного или нескольких каналов/чатов (`@username`, ссылка `t.me/...` или ID).
- Сохранение в JSON и/или CSV (CSV в UTF-8 с BOM — корректно открывается в Excel).
- Поля: `id`, `date`, `channel`, `sender_id`, `sender_name`, `text`, `views`, `forwards`, `media`, `url`.
- Догрузка только новых сообщений (`--min-id`).
- Список доступных диалогов (`dialogs`) — удобно, если не знаете username канала.

## Установка

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Заполните `.env`:

```
TG_API_ID=1234567
TG_API_HASH=ваш_api_hash
TG_SESSION=telegram_parser
```

`TG_API_ID` и `TG_API_HASH` выдаются в кабинете https://my.telegram.org → API development tools.

## Использование

```powershell
# Список доступных диалогов
python -m telegram_parser dialogs

# Выгрузить последние 200 сообщений канала в JSON и CSV
# (в PowerShell имя канала с @ берите в кавычки, иначе @ примется за splatting)
python -m telegram_parser parse "@durov" --limit 200 --format both --out data

# Несколько каналов, только сообщения с id > 1000
python -m telegram_parser parse "@channel1" "t.me/channel2" --limit 500 --min-id 1000

# Только CSV
python -m telegram_parser parse "@durov" --format csv
```

При первом запуске Telethon попросит ввести код подтверждения и, при необходимости, пароль двухфакторной аутентификации. Созданный `.session`-файл хранит авторизацию — не публикуйте его.

## Структура проекта

```
telegram_parser/
├── __init__.py
├── __main__.py      # точка входа: python -m telegram_parser
├── cli.py           # разбор аргументов командной строки
├── config.py        # загрузка настроек из .env
├── models.py        # модель ParsedMessage и экспорт в JSON/CSV
└── parser.py        # работа с Telegram через Telethon
```

## Ограничения и заметки

- Парсер видит только то, что доступно вашему аккаунту: публичные каналы и ваши личные чаты/группы.
- Соблюдайте [Terms of Service Telegram](https://telegram.org/tos) и не создавайте чрезмерную нагрузку (используйте `--limit` и паузы).
- Для больших выборок запускайте скрипт с запасом по времени; Telethon сам обрабатывает лимиты (FloodWait).
