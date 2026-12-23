from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence


@dataclass
class ParsedMessage:
    """Одно сообщение Telegram в нормализованном виде."""

    id: int
    date: str
    channel: str
    sender_id: int | None
    sender_name: str | None
    text: str
    views: int | None
    forwards: int | None
    media: str | None
    url: str | None


CSV_FIELDS: Sequence[str] = tuple(ParsedMessage.__dataclass_fields__)  # type: ignore[arg-type]


def save_json(messages: Iterable[ParsedMessage], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [asdict(message) for message in messages]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_csv(messages: Iterable[ParsedMessage], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig — чтобы Excel корректно открыл кириллицу.
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(CSV_FIELDS))
        writer.writeheader()
        for message in messages:
            writer.writerow(asdict(message))
    return path
