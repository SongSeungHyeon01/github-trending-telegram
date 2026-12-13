"""알림에서 뺄 레포를 고른다.

레포 이름과 원문 설명(번역 전)에 성인 콘텐츠 관련 단어가 있으면 막는다.
영어 단어는 단어 경계로만 찾아서 Essex, Java 같은 정상 단어가 걸리지 않게 한다.
"""
import re

from src.trending import Repo

BLOCKED_WORDS = [
    "adult", "hentai", "nsfw", "porn", "porno", "xxx", "r18", "r-18",
    "erotic", "erotica", "onlyfans", "jav", "sex", "sexy", "nude", "nudes",
]
BLOCKED_SUBSTRINGS = ["成人", "色情", "黄色网站", "成人片", "성인", "야동"]

_WORD_PATTERN = re.compile(r"(?<![a-z0-9])(" + "|".join(map(re.escape, BLOCKED_WORDS)) + r")(?![a-z0-9])")


def is_blocked(repo: Repo) -> bool:
    text = f"{repo.full_name} {repo.description or ''}".lower()
    if _WORD_PATTERN.search(text):
        return True
    return any(word in text for word in BLOCKED_SUBSTRINGS)
