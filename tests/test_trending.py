from pathlib import Path

from src.trending import Repo, parse_trending

FIXTURE = Path(__file__).parent / "fixtures" / "trending_2026-12-11.html"


def test_parse_fixture():
    repos = parse_trending(FIXTURE.read_text(encoding="utf-8"))
    assert len(repos) == 12
    r = repos[0]
    assert r.full_name == "langbot-app/LangBot"
    assert r.url == "https://github.com/langbot-app/LangBot"
    assert r.language == "Python"
    assert r.stars == 21736
    assert r.stars_today == 832
    assert r.description.startswith("AI agents that work in your chats")


def test_parse_missing_fields():
    html = '<article class="Box-row"><h2><a href="/a/b">a / b</a></h2></article>'
    assert parse_trending(html) == [Repo("a/b", "https://github.com/a/b", None, None, 0, 0)]


def test_parse_empty_page():
    assert parse_trending("<html></html>") == []
