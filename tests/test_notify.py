import pytest

import src.notify as notify
from src.notify import build_messages, format_repo, send_message
from src.trending import Repo

REPO = Repo("a/b", "https://github.com/a/b", "Tool", "Python", 21736, 832)


def test_format_full():
    assert format_repo(REPO) == (
        '<b><a href="https://github.com/a/b">a/b</a></b>\nPython · ⭐ 21,736 (+832)\nTool'
    )


def test_format_escapes_html():
    r = Repo("a/b", "https://github.com/a/b", "x < y & z", None, 1, 0)
    assert "x &lt; y &amp; z" in format_repo(r)


def test_format_without_language_or_description():
    r = Repo("a/b", "https://github.com/a/b", None, None, 5, 1)
    assert format_repo(r) == '<b><a href="https://github.com/a/b">a/b</a></b>\n⭐ 5 (+1)'


def test_build_messages_empty():
    assert build_messages([], "2026-12-11") == ["오늘은 새 레포 없음"]


def test_build_messages_header():
    msgs = build_messages([REPO], "2026-12-11")
    assert msgs[0].startswith("🔥 GitHub Trend Automation Bot\n새 레포 1개 · 2026-12-11\n\n")


def test_build_messages_splits_on_item_boundary():
    repos = [Repo(f"o/r{i}", f"https://github.com/o/r{i}", "d" * 300, "Go", 1, 1) for i in range(30)]
    msgs = build_messages(repos, "2026-12-11")
    assert len(msgs) > 1
    assert all(len(m) <= 4096 for m in msgs)
    assert sum(m.count("<b><a ") for m in msgs) == 30


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code
        self.ok = status_code < 400


def test_send_message_hides_token(monkeypatch):
    monkeypatch.setattr(notify.requests, "post", lambda *a, **k: FakeResponse(500))
    with pytest.raises(RuntimeError) as e:
        send_message("SECRET123", "1", "hi")
    assert "SECRET123" not in str(e.value)
    assert "500" in str(e.value)


def test_send_message_network_error_hides_token(monkeypatch):
    def boom(url, **kwargs):
        raise notify.requests.ConnectionError(f"failed to reach {url}")

    monkeypatch.setattr(notify.requests, "post", boom)
    with pytest.raises(RuntimeError) as e:
        send_message("SECRET123", "1", "hi")
    assert "SECRET123" not in str(e.value)
    assert e.value.__cause__ is None


def test_format_keeps_apostrophes_and_quotes_plain():
    r = Repo("a/b", "https://github.com/a/b", "it's \"fast\" > slow", None, 1, 0)
    assert format_repo(r).endswith("it's \"fast\" &gt; slow")
