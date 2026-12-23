"""설명이 없거나 너무 짧은 레포에 README의 소개 문장을 덧붙인다."""
import os
import re
from dataclasses import replace
from typing import Callable

import requests
from bs4 import BeautifulSoup

from src.filters import is_blocked
from src.trending import Repo

SHORT_DESCRIPTION = 40
MIN_INTRO = 40
MAX_INTRO = 250
# 소개가 아니라 안내·홍보인 문단
NOTICE = re.compile(r"\b(?:download|waitlist|coming soon|sign up|subscribe|official source)", re.IGNORECASE)


def _shorten(text: str, limit: int = MAX_INTRO) -> str:
    """문장 단위로 줄인다. 첫 문장부터 길면 단어 경계에서 자르고 …를 붙인다."""
    if len(text) <= limit:
        return text
    kept = ""
    for sentence in re.split(r"(?<=[.!?。！？])\s+", text):
        candidate = f"{kept} {sentence}".strip()
        if len(candidate) > limit:
            break
        kept = candidate
    return kept or text[:limit].rsplit(" ", 1)[0] + "…"


def extract_intro(html: str) -> str | None:
    """README HTML에서 처음 나오는 제대로 된 문단을 찾는다. 배지·언어 선택·메뉴 줄은 건너뛴다."""
    soup = BeautifulSoup(html, "html.parser")
    for p in soup.select("p"):
        if p.find_parent(["table", "blockquote", "li", "details"]):
            continue
        text = " ".join(p.get_text().split())
        linked = sum(len(" ".join(a.get_text().split())) for a in p.select("a"))
        if len(text) >= MIN_INTRO and linked * 2 < len(text) and not NOTICE.search(text):
            return _shorten(text)
    return None


def fetch_intro(full_name: str) -> str | None:
    headers = {"Accept": "application/vnd.github.html+json", "User-Agent": "trending-telegram-bot"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = requests.get(f"https://api.github.com/repos/{full_name}/readme", headers=headers, timeout=15)
    except requests.RequestException:
        return None
    if not resp.ok:
        print(f"README를 못 읽음: {full_name} (HTTP {resp.status_code})")
        return None
    resp.encoding = "utf-8"
    return extract_intro(resp.text)


def add_intros(repos: list[Repo], fetch: Callable[[str], str | None] = fetch_intro) -> list[Repo]:
    result = []
    for repo in repos:
        description = repo.description or ""
        if len(description) < SHORT_DESCRIPTION:
            intro = fetch(repo.full_name)
            if intro:
                longer = replace(repo, description=f"{description}\n{intro}".strip())
                if not is_blocked(longer):
                    repo = longer
        result.append(repo)
    return result
