"""텔레그램 메시지를 만들고 보낸다."""
from html import escape

import requests

from src.trending import Repo

NO_NEW_MESSAGE = "오늘은 새 레포 없음"
TELEGRAM_LIMIT = 4096


def format_repo(repo: Repo) -> str:
    title = f'<b><a href="{escape(repo.url)}">{escape(repo.full_name, quote=False)}</a></b>'
    stats = f"⭐ {repo.stars:,} (+{repo.stars_today:,})"
    if repo.language:
        stats = f"{escape(repo.language, quote=False)} · {stats}"
    lines = [title, stats]
    if repo.description:
        lines.append(escape(repo.description, quote=False))
    return "\n".join(lines)


def build_messages(repos: list[Repo], date: str, limit: int = TELEGRAM_LIMIT) -> list[str]:
    if not repos:
        return [NO_NEW_MESSAGE]
    messages = []
    current = f"🔥 GitHub Trend Automation Bot\n새 레포 {len(repos)}개 · {date}"
    for repo in repos:
        item = format_repo(repo)
        if len(item) > limit:
            item = item[:limit]
        candidate = f"{current}\n\n{item}"
        if len(candidate) <= limit:
            current = candidate
        else:
            messages.append(current)
            current = item
    messages.append(current)
    return messages


def send_message(token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=30)
    except requests.RequestException as exc:
        # 예외 메시지에 URL(=토큰)이 들어 있으므로 종류만 남기고 원인 연결을 끊는다.
        raise RuntimeError(f"텔레그램 전송 실패: {type(exc).__name__}") from None
    if not resp.ok:
        raise RuntimeError(f"텔레그램 전송 실패: HTTP {resp.status_code}")
