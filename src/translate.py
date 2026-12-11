"""레포 설명을 한국어로 번역한다.

가입·키가 필요 없는 무료 구글 번역 경로를 쓴다. 공식 API가 아니라서 언제든 막힐 수 있으므로,
실패하면 None을 돌려주고 호출하는 쪽은 영어 원문을 그대로 보낸다.
"""
import re
from dataclasses import replace
from typing import Callable

import requests

from src.trending import Repo

TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
HANGUL = re.compile(r"[가-힣]")


def translate_ko(text: str) -> str | None:
    if HANGUL.search(text):
        return text
    try:
        resp = requests.get(
            TRANSLATE_URL,
            params={"client": "gtx", "sl": "auto", "tl": "ko", "dt": "t", "q": text},
            timeout=15,
        )
        if not resp.ok:
            return None
        segments = resp.json()[0]
        translated = "".join(seg[0] for seg in segments if seg and seg[0])
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None
    return translated.strip() or None


def translate_repos(repos: list[Repo], translate: Callable[[str], str | None] = translate_ko) -> list[Repo]:
    result = []
    for repo in repos:
        if repo.description:
            translated = translate(repo.description)
            if translated:
                repo = replace(repo, description=translated)
        result.append(repo)
    return result
