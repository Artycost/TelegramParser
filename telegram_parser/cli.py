from __future__ import annotations

import argparse
import asyncio
import re
from datetime import datetime
from pathlib import Path

from .config import BASE_DIR, Config
from .models import ParsedMessage, save_csv, save_json
from .parser import TelegramParser


def _slug(value: str) -> str:
    """Безопасное имя файла из названия канала или ссылки."""
    cleaned = re.sub(r"^https?://t\.me/", "", value).lstrip("@")
    return re.sub(r"[^0-9A-Za-zА-Яа-я_.-]+", "_", cleaned).strip("_") or "channel"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="telegram_parser",
        description="Выгрузка сообщений Telegram в JSON и CSV.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    parse_cmd = sub.add_parser("parse", help="Выгрузить сообщения из канала(ов)")
    parse_cmd.add_argument("channels", nargs="+", help="@username, ссылка t.me/... или ID чата")
    parse_cmd.add_argument("--limit", type=int, default=100, help="Сколько последних сообщений брать (по умолчанию 100)")
    parse_cmd.add_argument("--min-id", type=int, default=0, help="Брать только сообщения с id больше указанного")
    parse_cmd.add_argument("--format", choices=("json", "csv", "both"), default="both", help="Формат вывода")
    parse_cmd.add_argument("--out", type=Path, default=BASE_DIR / "data", help="Папка для сохранения")

    dialogs_cmd = sub.add_parser("dialogs", help="Показать доступные диалоги")
    dialogs_cmd.add_argument("--limit", type=int, default=50, help="Сколько диалогов показать")
    return parser


async def _run_parse(args: argparse.Namespace, config: Config) -> int:
    all_messages: list[ParsedMessage] = []
    async with TelegramParser(config) as tg:
        for channel in args.channels:
            print(f"Читаю {channel} (лимит {args.limit})...")
            messages = await tg.parse_channel(channel, limit=args.limit, min_id=args.min_id)
            print(f"  получено сообщений: {len(messages)}")
            all_messages.extend(messages)

            if args.format in ("json", "both"):
                path = save_json(messages, args.out / f"{_slug(channel)}.json")
                print(f"  JSON: {path}")
            if args.format in ("csv", "both"):
                path = save_csv(messages, args.out / f"{_slug(channel)}.csv")
                print(f"  CSV:  {path}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.format in ("json", "both"):
        print("Всего JSON:", save_json(all_messages, args.out / f"all_{stamp}.json"))
    if args.format in ("csv", "both"):
        print("Всего CSV: ", save_csv(all_messages, args.out / f"all_{stamp}.csv"))
    return 0


async def _run_dialogs(args: argparse.Namespace, config: Config) -> int:
    async with TelegramParser(config) as tg:
        for line in await tg.list_dialogs(limit=args.limit):
            print(line)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        config = Config.from_env()
    except RuntimeError as exc:
        print(f"Ошибка: {exc}")
        return 1

    try:
        if args.command == "parse":
            return asyncio.run(_run_parse(args, config))
        if args.command == "dialogs":
            return asyncio.run(_run_dialogs(args, config))
    except KeyboardInterrupt:
        print("Прервано пользователем.")
        return 130
    return 0
