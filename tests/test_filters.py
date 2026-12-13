import pytest

from src.filters import is_blocked
from src.main import select
from src.trending import Repo


def repo(name, description=None):
    return Repo(name, f"https://github.com/{name}", description, "TypeScript", 1, 0)


@pytest.mark.parametrize(
    "name, description",
    [
        ("twobirdsfly/Hentai-Park", "Cross-platform adult content client"),
        ("someone/app", "NSFW image gallery"),
        ("someone/porn-downloader", None),
        ("someone/tool", "Download videos from xxx sites"),
        ("someone/r18-reader", "Manga reader"),
        ("someone/tool", "成人视频 客户端"),
        ("someone/tool", "Erotic story generator"),
        ("someone/tool", "OnlyFans scraper"),
    ],
)
def test_blocks_adult_repos(name, description):
    assert is_blocked(repo(name, description))


@pytest.mark.parametrize(
    "name, description",
    [
        ("langbot-app/LangBot", "AI agents that work in your chats"),
        ("someone/essex-map", "Map of Essex county"),
        ("someone/javelin", "Java build tool"),
        ("someone/sussex", "University of Sussex course notes"),
        ("someone/tool", None),
    ],
)
def test_keeps_normal_repos(name, description):
    assert not is_blocked(repo(name, description))


def test_select_drops_blocked_and_keeps_order():
    repos = [repo("a/one", "Fast tool"), repo("b/Hentai-Park", "adult content"), repo("c/two", "Other tool")]
    assert [r.full_name for r in select(repos)] == ["a/one", "c/two"]
