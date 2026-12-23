import pytest

import src.translate as translate
from src.translate import fix_terms, translate_ko, translate_repos
from src.trending import Repo


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(translate, "RETRY_WAIT", 0)


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.ok = status_code < 400

    def json(self):
        return self._payload


def test_translate_joins_segments(monkeypatch):
    payload = [[["안녕하세요. ", "Hello. ", None], ["세계", "World", None]], None, "en"]
    monkeypatch.setattr(translate.requests, "get", lambda *a, **k: FakeResponse(payload))
    assert translate_ko("Hello. World") == "안녕하세요. 세계"


def test_translate_returns_none_on_http_error(monkeypatch):
    monkeypatch.setattr(translate.requests, "get", lambda *a, **k: FakeResponse(None, 429))
    assert translate_ko("Hello") is None


def test_translate_returns_none_on_network_error(monkeypatch):
    def boom(*a, **k):
        raise translate.requests.ConnectionError("down")

    monkeypatch.setattr(translate.requests, "get", boom)
    assert translate_ko("Hello") is None


def test_translate_returns_none_on_unexpected_shape(monkeypatch):
    monkeypatch.setattr(translate.requests, "get", lambda *a, **k: FakeResponse({"weird": True}))
    assert translate_ko("Hello") is None


def test_translate_skips_korean_text(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("should not call the network")

    monkeypatch.setattr(translate.requests, "get", fail)
    assert translate_ko("이미 한국어 설명") == "이미 한국어 설명"


def test_translate_repos_replaces_description_and_falls_back():
    repos = [
        Repo("a/1", "https://github.com/a/1", "Fast tool", None, 1, 0),
        Repo("a/2", "https://github.com/a/2", "Broken", None, 1, 0),
        Repo("a/3", "https://github.com/a/3", None, None, 1, 0),
    ]
    fake = {"Fast tool": "빠른 도구"}.get
    result = translate_repos(repos, fake)
    assert [r.description for r in result] == ["빠른 도구", "Broken", None]
    assert [r.full_name for r in result] == ["a/1", "a/2", "a/3"]


def test_translate_retries_after_temporary_failure(monkeypatch):
    responses = iter([FakeResponse(None, 429), FakeResponse([[["안녕", "Hello"]]])])
    monkeypatch.setattr(translate.requests, "get", lambda *a, **k: next(responses))
    assert translate_ko("Hello") == "안녕"


def test_translate_rejects_truncated_translation(monkeypatch):
    payload = [[["안녕하세요. ", "Hello. ", None]], None, "en"]
    monkeypatch.setattr(translate.requests, "get", lambda *a, **k: FakeResponse(payload))
    assert translate_ko("Hello. World") is None


def test_translate_english_text_containing_a_korean_word(monkeypatch):
    text = "A fast HWP (한글) document parser"
    monkeypatch.setattr(translate.requests, "get", lambda *a, **k: FakeResponse([[["빠른 HWP(한글) 문서 파서", text]]]))
    assert translate_ko(text) == "빠른 HWP(한글) 문서 파서"


@pytest.mark.parametrize(
    "source, translated, expected",
    [
        ("Agent Skills for Google products and technologies", "Google 제품 및 기술에 대한 상담사 기술", "Google 제품 및 기술에 대한 에이전트 스킬"),
        ("An AI skill that provides design", "디자인을 제공하는 AI 기술입니다.", "디자인을 제공하는 AI 스킬입니다."),
        ("AI training and inference workloads", "AI 교육 및 추론 워크로드", "AI 학습 및 추론 워크로드"),
        ("A training course for developers", "개발자를 위한 교육 과정", "개발자를 위한 교육 과정"),
        ("Open technology for everyone", "모두를 위한 개방형 기술", "모두를 위한 개방형 기술"),
        ("Collection of agent skills", "상담원 기술 컬렉션", "에이전트 스킬 컬렉션"),
        ("Call center counselor app", "콜센터 상담사 앱", "콜센터 상담사 앱"),
    ],
)
def test_fix_terms(source, translated, expected):
    assert fix_terms(source, translated) == expected
