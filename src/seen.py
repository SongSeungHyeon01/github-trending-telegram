"""이미 보낸 레포 기록(data/seen.json)을 다룬다."""
import json
from pathlib import Path

from src.trending import Repo


def load_seen(path: Path) -> dict[str, str]:
    path = Path(path)
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8").strip()
    return json.loads(text) if text else {}


def filter_new(repos: list[Repo], seen: dict[str, str]) -> list[Repo]:
    return [r for r in repos if r.full_name not in seen]


def mark_seen(seen: dict[str, str], repos: list[Repo], today: str) -> dict[str, str]:
    result = dict(seen)
    for r in repos:
        result.setdefault(r.full_name, today)
    return result


def save_seen(path: Path, seen: dict[str, str]) -> None:
    text = json.dumps(seen, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
