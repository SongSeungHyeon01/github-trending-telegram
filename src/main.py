"""매일 실행되는 진입점: 트렌딩 수집 → 새 레포 고르기 → 텔레그램 전송 → 기록 저장."""
import argparse
import os
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Callable

from src.filters import is_blocked
from src.notify import build_messages, send_message
from src.readme import add_intros
from src.seen import filter_new, load_seen, mark_seen, save_seen
from src.translate import translate_ko, translate_repos
from src.trending import Repo, fetch_trending, parse_trending

SEEN_PATH = Path(__file__).resolve().parent.parent / "data" / "seen.json"
KST = timezone(timedelta(hours=9))
SEND_FROM = time(8, 30)
PARSE_FAILURE_MESSAGE = "⚠️ 트렌딩 파싱 실패: 레포를 하나도 찾지 못했어요"


def select(repos: list[Repo]) -> list[Repo]:
    """알림에 넣을 레포를 고른다. 성인·부적절한 레포는 뺀다(src/filters.py).

    관심 분야만 받고 싶으면 여기에 조건을 더한다.
    예) 특정 언어만: and r.language in {"Python", "TypeScript"}
    """
    return [r for r in repos if not is_blocked(r)]


def is_too_early(now: datetime, event: str | None) -> bool:
    """GitHub 예비 예약이 몇 시간 늦어 새벽에 돌면 True. 외부 알람과 수동 실행은 막지 않는다."""
    return event == "schedule" and now.astimezone(KST).time() < SEND_FROM


def run(
    today: str,
    seen_path: Path,
    fetch: Callable[[], str],
    send: Callable[[str], None],
    translate: Callable[[str], str | None] = lambda text: None,
    enrich: Callable[[list[Repo]], list[Repo]] = lambda repos: repos,
) -> int:
    # 여러 곳(외부 알람, GitHub 예약, 수동)에서 실행돼도 알림은 하루 한 번만 보낸다.
    last_sent_path = Path(seen_path).with_name("last_sent.txt")
    if last_sent_path.exists() and last_sent_path.read_text(encoding="utf-8").strip() == today:
        print(f"{today} 알림은 이미 보냈어요. 건너뜁니다.")
        return 0
    repos = parse_trending(fetch())
    if not repos:
        send(PARSE_FAILURE_MESSAGE)
        return 1
    seen = load_seen(seen_path)
    new_repos = select(filter_new(repos, seen))
    for message in build_messages(translate_repos(enrich(new_repos), translate), today):
        send(message)
    save_seen(seen_path, mark_seen(seen, new_repos, today))
    last_sent_path.write_text(today + "\n", encoding="utf-8", newline="\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GitHub 트렌딩 새 레포를 텔레그램으로 보낸다.")
    parser.add_argument("--dry-run", action="store_true", help="전송·기록 없이 메시지를 화면에 출력")
    args = parser.parse_args(argv)
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")

    if args.dry_run:
        sys.stdout.reconfigure(encoding="utf-8")
        seen = load_seen(SEEN_PATH)
        repos = parse_trending(fetch_trending())
        if not repos:
            print(PARSE_FAILURE_MESSAGE)
            return 1
        for message in build_messages(translate_repos(add_intros(select(filter_new(repos, seen)))), today):
            print(message, end="\n\n---\n\n")
        return 0

    if is_too_early(now, os.environ.get("GITHUB_EVENT_NAME")):
        print(f"아직 {SEND_FROM:%H:%M} 전이라 건너뜁니다. (현재 {now:%H:%M} KST)")
        return 0

    missing = [name for name in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID") if not os.environ.get(name)]
    if missing:
        print(f"환경변수가 없어요: {', '.join(missing)}", file=sys.stderr)
        return 2
    token, chat_id = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    return run(today, SEEN_PATH, fetch_trending, lambda text: send_message(token, chat_id, text), translate_ko, add_intros)


if __name__ == "__main__":
    sys.exit(main())
