from pathlib import Path

import pytest

from src.main import PARSE_FAILURE_MESSAGE, run
from src.seen import load_seen

FIXTURE_HTML = (Path(__file__).parent / "fixtures" / "trending_2026-12-11.html").read_text(encoding="utf-8")


def recorder():
    sent = []
    return sent, sent.append


def test_run_sends_and_records(tmp_path):
    seen_path = tmp_path / "seen.json"
    sent, send = recorder()
    assert run("2026-12-11", seen_path, lambda: FIXTURE_HTML, send) == 0
    assert sum(m.count("<b><a ") for m in sent) == 12
    assert len(load_seen(seen_path)) == 12


def test_run_second_time_no_new(tmp_path):
    seen_path = tmp_path / "seen.json"
    run("2026-12-11", seen_path, lambda: FIXTURE_HTML, lambda m: None)
    sent, send = recorder()
    assert run("2026-12-12", seen_path, lambda: FIXTURE_HTML, send) == 0
    assert sent == ["오늘은 새 레포 없음"]


def test_run_parse_failure(tmp_path):
    seen_path = tmp_path / "seen.json"
    seen_path.write_text('{"a/b": "2026-12-01"}\n', encoding="utf-8")
    before = seen_path.read_text(encoding="utf-8")
    sent, send = recorder()
    assert run("2026-12-11", seen_path, lambda: "<html></html>", send) == 1
    assert sent == [PARSE_FAILURE_MESSAGE]
    assert seen_path.read_text(encoding="utf-8") == before


def test_send_failure_keeps_seen(tmp_path):
    seen_path = tmp_path / "seen.json"
    seen_path.write_text("{}\n", encoding="utf-8")

    def failing_send(text):
        raise RuntimeError("텔레그램 전송 실패: HTTP 500")

    with pytest.raises(RuntimeError):
        run("2026-12-11", seen_path, lambda: FIXTURE_HTML, failing_send)
    assert seen_path.read_text(encoding="utf-8") == "{}\n"


def test_run_sends_translated_descriptions(tmp_path):
    sent, send = recorder()
    translate = lambda text: "번역됨: " + text[:10]
    run("2026-12-11", tmp_path / "seen.json", lambda: FIXTURE_HTML, send, translate)
    body = "\n".join(sent)
    assert body.count("번역됨: ") == 12
    assert "AI agents that work in your chats" not in body


def test_run_translation_failure_sends_original(tmp_path):
    sent, send = recorder()
    run("2026-12-11", tmp_path / "seen.json", lambda: FIXTURE_HTML, send, lambda text: None)
    assert "AI agents that work in your chats" in "\n".join(sent)


def test_run_skips_when_already_sent_today(tmp_path):
    seen_path = tmp_path / "seen.json"
    run("2026-12-13", seen_path, lambda: FIXTURE_HTML, lambda m: None)
    sent, send = recorder()
    assert run("2026-12-13", seen_path, lambda: FIXTURE_HTML, send) == 0
    assert sent == []


def test_run_sends_again_next_day(tmp_path):
    seen_path = tmp_path / "seen.json"
    run("2026-12-13", seen_path, lambda: FIXTURE_HTML, lambda m: None)
    sent, send = recorder()
    run("2026-12-14", seen_path, lambda: FIXTURE_HTML, send)
    assert sent == ["오늘은 새 레포 없음"]


def test_run_failed_send_does_not_mark_day_done(tmp_path):
    seen_path = tmp_path / "seen.json"

    def failing_send(text):
        raise RuntimeError("텔레그램 전송 실패: HTTP 500")

    with pytest.raises(RuntimeError):
        run("2026-12-13", seen_path, lambda: FIXTURE_HTML, failing_send)
    sent, send = recorder()
    run("2026-12-13", seen_path, lambda: FIXTURE_HTML, send)
    assert sum(m.count("<b><a ") for m in sent) == 12
