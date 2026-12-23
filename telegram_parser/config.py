from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Config:
    """Настройки подключения к Telegram, загруженные из окружения / .env."""

    api_id: int
    api_hash: str
    session_name: str = "telegram_parser"

    @classmethod
    def from_env(cls) -> "Config":
        raw_id = os.getenv("TG_API_ID") or os.getenv("API_ID")
        api_hash = os.getenv("TG_API_HASH") or os.getenv("API_HASH")
        session_name = os.getenv("TG_SESSION") or "telegram_parser"

        if not raw_id or not api_hash:
            raise RuntimeError(
                "Не заданы TG_API_ID и TG_API_HASH. "
                "Скопируйте .env.example в .env и заполните данные с https://my.telegram.org."
            )

        try:
            api_id = int(raw_id)
        except ValueError as exc:
            raise RuntimeError("TG_API_ID должен быть числом.") from exc

        return cls(api_id=api_id, api_hash=api_hash, session_name=session_name)

    @property
    def session_path(self) -> Path:
        """Путь к файлу сессии: относительные имена кладём рядом с проектом."""
        path = Path(self.session_name)
        return path if path.is_absolute() else BASE_DIR / path
