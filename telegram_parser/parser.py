from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from telethon import TelegramClient
from telethon.tl.custom import Message

from .config import Config
from .models import ParsedMessage


def _sender_name(sender: Any) -> str | None:
    if sender is None:
        return None
    title = getattr(sender, "title", None)
    if title:
        return str(title)
    parts = [getattr(sender, "first_name", None), getattr(sender, "last_name", None)]
    name = " ".join(part for part in parts if part)
    return name or getattr(sender, "username", None)


def _media_kind(message: Message) -> str | None:
    if message.media is None:
        return None
    return type(message.media).__name__


def _message_url(channel: str, message_id: int) -> str | None:
    username = channel.lstrip("@")
    if channel.startswith("@"):
        return f"https://t.me/{username}/{message_id}"
    return None


class TelegramParser:
    """Асинхронная обёртка над Telethon для выгрузки сообщений."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self._client: TelegramClient | None = None

    async def __aenter__(self) -> "TelegramParser":
        self._client = TelegramClient(
            str(self.config.session_path),
            self.config.api_id,
            self.config.api_hash,
        )
        await self._client.start()
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        if self._client is not None:
            await self._client.disconnect()
            self._client = None

    @property
    def client(self) -> TelegramClient:
        if self._client is None:
            raise RuntimeError("Клиент не запущен. Используйте async with TelegramParser(config).")
        return self._client

    async def list_dialogs(self, limit: int | None = None) -> list[str]:
        """Вернуть строки вида «название — @username — id» для ваших диалогов."""
        lines: list[str] = []
        async for dialog in self.client.iter_dialogs(limit=limit):
            username = f"@{dialog.entity.username}" if getattr(dialog.entity, "username", None) else "-"
            lines.append(f"{dialog.name} | {username} | {dialog.id}")
        return lines

    async def parse_channel(
        self,
        channel: str,
        limit: int = 100,
        min_id: int = 0,
    ) -> list[ParsedMessage]:
        """Выгрузить до `limit` последних сообщений канала (с id > min_id)."""
        entity = await self.client.get_entity(channel)
        display = f"@{entity.username}" if getattr(entity, "username", None) else str(channel)
        result: list[ParsedMessage] = []

        async for message in self.client.iter_messages(entity, limit=limit, min_id=min_id):
            if not isinstance(message, Message):
                continue

            sender = await message.get_sender()
            date = message.date.astimezone(timezone.utc).isoformat() if message.date else ""

            result.append(
                ParsedMessage(
                    id=message.id,
                    date=date,
                    channel=display,
                    sender_id=message.sender_id,
                    sender_name=_sender_name(sender),
                    text=message.text or "",
                    views=message.views,
                    forwards=message.forwards,
                    media=_media_kind(message),
                    url=_message_url(display, message.id),
                )
            )

        # iter_messages отдаёт новые сообщения первыми — сохраняем в хронологическом порядке.
        result.reverse()
        return result
