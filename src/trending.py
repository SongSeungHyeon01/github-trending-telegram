"""GitHub 트렌딩 페이지를 받아 레포 목록으로 바꾼다."""
import re
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup

TRENDING_URL = "https://github.com/trending?since=daily"
GITHUB = "https://github.com"


@dataclass(frozen=True)
class Repo:
    full_name: str
    url: str
    description: str | None
    language: str | None
    stars: int
    stars_today: int


def _to_int(text: str | None) -> int:
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else 0


def _text(tag) -> str | None:
    if tag is None:
        return None
    value = " ".join(tag.get_text(" ", strip=True).split())
    return value or None


def parse_trending(html: str) -> list[Repo]:
    soup = BeautifulSoup(html, "html.parser")
    repos = []
    for row in soup.select("article.Box-row"):
        link = row.select_one("h2 a[href]")
        if link is None:
            continue
        href = link["href"].strip()
        today = _text(row.select_one("span.float-sm-right"))
        today_match = re.search(r"([\d,]+)\s+stars?", today or "")
        repos.append(
            Repo(
                full_name=href.strip("/"),
                url=GITHUB + href,
                description=_text(row.select_one("p")),
                language=_text(row.select_one('span[itemprop="programmingLanguage"]')),
                stars=_to_int(_text(row.select_one('a[href$="/stargazers"]'))),
                stars_today=_to_int(today_match.group(1)) if today_match else 0,
            )
        )
    return repos


def fetch_trending(url: str = TRENDING_URL) -> str:
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (trending-telegram-bot)"}, timeout=30)
    resp.raise_for_status()
    return resp.text
