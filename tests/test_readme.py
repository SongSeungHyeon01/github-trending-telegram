import src.readme as readme
from src.readme import MAX_INTRO, add_intros, extract_intro, fetch_intro
from src.trending import Repo

INTRO = "This repository contains a curated collection of Codex plugin examples."


def repo(description):
    return Repo("a/b", "https://github.com/a/b", description, None, 1, 0)


def test_extract_intro_skips_badges_and_menus():
    html = f"""<h1>Plugins</h1><p><a href="x"><img alt="badge"></a></p><p>Short line</p>
    <p><a href="1">English documentation</a> | <a href="2">Chinese documentation</a></p>
    <p>{INTRO}</p><p>Another paragraph that is also long enough to be used.</p>"""
    assert extract_intro(html) == INTRO


def test_extract_intro_returns_none_without_paragraph():
    assert extract_intro("<h1>Title</h1>") is None


def test_extract_intro_skips_notices():
    html = f"<p>Head over to the Releases page to download the install wizard.</p><p>{INTRO}</p>"
    assert extract_intro(html) == INTRO


def test_long_intro_is_cut_at_sentence_end():
    first = "This is the first complete sentence of the introduction."
    assert extract_intro(f"<p>{first} {'word ' * 100}.</p>") == first


def test_very_long_sentence_is_cut_at_word_with_ellipsis():
    intro = extract_intro(f"<p>{'word ' * 200}</p>")
    assert intro.endswith("word…") and len(intro) <= MAX_INTRO + 1


def test_add_intros_only_for_short_or_missing_descriptions():
    long = "A long description that already explains what this project does."
    result = add_intros([repo("OpenAI Plugins"), repo(None), repo(long)], lambda name: INTRO)
    assert [r.description for r in result] == [f"OpenAI Plugins\n{INTRO}", INTRO, long]


def test_add_intros_keeps_repo_when_readme_missing_or_blocked():
    assert add_intros([repo("Tool")], lambda name: None) == [repo("Tool")]
    assert add_intros([repo("Tool")], lambda name: "A collection of nsfw images") == [repo("Tool")]


def test_fetch_intro_returns_none_on_network_error(monkeypatch):
    def boom(*a, **k):
        raise readme.requests.ConnectionError("down")

    monkeypatch.setattr(readme.requests, "get", boom)
    assert fetch_intro("a/b") is None
