import src.translate as translate
from src.translate import translate_ko, translate_repos
from src.trending import Repo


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
