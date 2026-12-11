from src.seen import filter_new, load_seen, mark_seen, save_seen
from src.trending import Repo


def repo(name):
    return Repo(name, f"https://github.com/{name}", None, None, 0, 0)


def test_load_missing_file(tmp_path):
    assert load_seen(tmp_path / "nope.json") == {}


def test_load_empty_file(tmp_path):
    p = tmp_path / "seen.json"
    p.write_text("", encoding="utf-8")
    assert load_seen(p) == {}


def test_filter_new_keeps_order():
    repos = [repo("a/1"), repo("a/2"), repo("a/3")]
    assert filter_new(repos, {"a/2": "2026-12-01"}) == [repo("a/1"), repo("a/3")]


def test_mark_seen_keeps_first_date():
    seen = {"a/b": "2026-12-01"}
    result = mark_seen(seen, [repo("a/b"), repo("c/d")], "2026-12-11")
    assert result == {"a/b": "2026-12-01", "c/d": "2026-12-11"}
    assert seen == {"a/b": "2026-12-01"}


def test_save_load_roundtrip(tmp_path):
    p = tmp_path / "seen.json"
    save_seen(p, {"b/b": "2026-12-11", "a/a": "2026-12-10"})
    assert load_seen(p) == {"a/a": "2026-12-10", "b/b": "2026-12-11"}
    assert p.read_text(encoding="utf-8").endswith("}\n")


def test_save_creates_missing_directory(tmp_path):
    p = tmp_path / "data" / "seen.json"
    save_seen(p, {"a/b": "2026-12-11"})
    assert load_seen(p) == {"a/b": "2026-12-11"}
