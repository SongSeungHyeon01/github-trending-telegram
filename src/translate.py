"""레포 설명을 한국어로 번역한다.

가입·키가 필요 없는 무료 구글 번역 경로를 쓴다. 공식 API가 아니라서 언제든 막힐 수 있으므로,
실패하면 None을 돌려주고 호출하는 쪽은 영어 원문을 그대로 보낸다.
"""
import re
import time
from dataclasses import replace
from typing import Callable

import requests

from src.trending import Repo

TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
HANGUL = re.compile(r"[가-힣]")
LETTER = re.compile(r"[^\W\d_]")
ATTEMPTS = 3
RETRY_WAIT = 1.0


def _mostly_korean(text: str) -> bool:
    return len(HANGUL.findall(text)) * 2 > len(LETTER.findall(text))


def _squash(text: str) -> str:
    return "".join(text.split())


def fix_terms(source: str, translated: str) -> str:
    """번역기가 자주 틀리는 개발 용어를, 원문에 그 단어가 있을 때만 바로잡는다.

    바꾸는 말끼리 받침이 같은 부류라 뒤에 붙은 조사(을/를, 으로/로)는 그대로 맞는다.
    """

    def has(pattern: str) -> bool:
        return re.search(rf"\b(?:{pattern})", source, re.IGNORECASE) is not None

    if has(r"agents?\b"):
        translated = translated.replace("상담사", "에이전트")
        # '상담원'은 받침이 있어 조사가 달라지므로, 조사 없이 쓰인 경우만 바꾼다.
        translated = re.sub(r"상담원(?=\s|$)", "에이전트", translated)
    if has(r"skills?\b"):
        # 원문에 technology 등이 함께 있으면 진짜 '기술'일 수 있어서 '에이전트 기술'만 바꾼다.
        pattern = r"(?<=에이전트 )기술(?!적)" if has("tech") else r"기술(?!적)"
        translated = re.sub(pattern, "스킬", translated)
    if has(r"training\b") and not has("educat|course|teach|tutorial|learn|student"):
        translated = translated.replace("교육", "학습")
    return translated


def _request(text: str) -> str | None:
    try:
        resp = requests.get(
            TRANSLATE_URL,
            params={"client": "gtx", "sl": "auto", "tl": "ko", "dt": "t", "q": text},
            timeout=15,
        )
        if not resp.ok:
            return None
        segments = [seg for seg in resp.json()[0] if seg]
        translated = "".join(seg[0] or "" for seg in segments)
        covered = "".join(seg[1] or "" for seg in segments)
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None
    # 응답에는 번역한 원문도 들어 있다. 원문 일부가 빠졌으면 잘린 번역이므로 쓰지 않는다.
    if _squash(covered) != _squash(text):
        return None
    return translated.strip() or None


def translate_ko(text: str) -> str | None:
    if _mostly_korean(text):
        return text
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(RETRY_WAIT * attempt)
        translated = _request(text)
        if translated:
            return fix_terms(text, translated)
    return None


def translate_repos(repos: list[Repo], translate: Callable[[str], str | None] = translate_ko) -> list[Repo]:
    result = []
    for repo in repos:
        if repo.description:
            translated = translate(repo.description)
            if translated:
                repo = replace(repo, description=translated)
            else:
                print(f"번역 실패, 원문으로 보냄: {repo.full_name}")
        result.append(repo)
    return result
