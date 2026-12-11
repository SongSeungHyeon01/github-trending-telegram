# GitHub 트렌딩 → 텔레그램 알림 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 매일 GitHub 일간 트렌딩에서 전에 보낸 적 없는 레포만 골라 텔레그램으로 보낸다.

**Architecture:** GitHub Actions가 매일 Python 스크립트를 실행한다. 스크립트는 트렌딩 HTML 파싱 → `data/seen.json` 기준 중복 제거 → 필터 훅(지금은 모두 통과) → 텔레그램 전송 순서로 동작한다. 전송에 성공하면 `seen.json`을 갱신하고 workflow가 커밋한다.

**Tech Stack:** Python 3.12, requests, beautifulsoup4, pytest, GitHub Actions

**Spec:** `docs/2026-12-11-github-trending-telegram-design.md`

## Global Constraints

- 비밀값은 환경변수 `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`로만 읽는다. 코드, 테스트, 커밋, 로그 어디에도 값을 남기지 않는다.
- 스케줄: cron `0 0 * * *` (UTC 00:00 = KST 09:00) + `workflow_dispatch`.
- 수집 URL: `https://github.com/trending?since=daily`
- Telegram `sendMessage`는 `parse_mode=HTML`, `disable_web_page_preview=true`로 보낸다. 메시지 하나는 4096자 이하.
- 새 레포가 없는 날의 메시지: `오늘은 새 레포 없음`
- 파싱 결과가 0개면 텔레그램으로 `⚠️ 트렌딩 파싱 실패: 레포를 하나도 찾지 못했어요` 를 보내고 exit code 1로 끝낸다.
- 테스트는 네트워크를 쓰지 않는다. fetch/send는 주입한 가짜 함수로 대체한다.

## Review Focus

1. 설명에 `<`, `&`, `>`가 들어간 레포: HTML 이스케이프해서 텔레그램 파싱 오류가 나지 않아야 한다. → Task 3 `test_format_escapes_html`
2. 설명이나 언어가 없는 레포: 해당 필드를 생략하고 정상 출력해야 한다. → Task 1 `test_parse_missing_fields`, Task 3 `test_format_without_language_or_description`
3. 텔레그램 전송 실패(HTTP 오류): `seen.json`을 갱신하지 않아야 다음 날 다시 보낸다. → Task 4 `test_send_failure_keeps_seen`
4. `seen.json`이 없거나 비어 있는 첫 실행: 빈 기록으로 보고 전부 보낸다. → Task 2 `test_load_missing_file`
5. 레포가 많아 4096자를 넘는 경우: 레포 항목 중간에서 자르지 않고 항목 단위로 나눈다. → Task 3 `test_build_messages_splits_on_item_boundary`

---

### Task 1: 프로젝트 골격 + 트렌딩 파서

**Files:**
- Create: `requirements.txt` (`requests`, `beautifulsoup4`, `pytest`), `.gitignore` (`__pycache__/`, `.venv/`, `.env`, `.pytest_cache/`), `src/__init__.py`, `src/trending.py`
- Create: `tests/fixtures/trending_2026-12-11.html` (실제 페이지 저장본. 이 계획을 쓸 때 받은 사본은 12개 `article.Box-row`)
- Test: `tests/test_trending.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Repo: full_name: str; url: str; description: str | None; language: str | None; stars: int; stars_today: int`
  - `parse_trending(html: str) -> list[Repo]`
  - `fetch_trending(url: str = TRENDING_URL) -> str` (User-Agent 지정, timeout 30초, `raise_for_status`)

HTML 구조: 행 = `article.Box-row`. 이름 = `h2 a[href]` (`/owner/repo` → `owner/repo`, url은 `https://github.com` + href). 설명 = `p` 텍스트(strip, 없으면 None). 언어 = `span[itemprop=programmingLanguage]`. 총 별 = `a[href$="/stargazers"]` 텍스트에서 쉼표 제거 후 int. 오늘 별 = `span.float-sm-right` 텍스트 `"832 stars today"`에서 숫자 추출(없으면 0).

- [ ] **Step 1: 테스트 작성**
```python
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
```
- [ ] **Step 2:** `pytest tests/test_trending.py -v` → FAIL (import 오류)
- [ ] **Step 3:** `src/trending.py` 구현
- [ ] **Step 4:** `pytest tests/test_trending.py -v` → 3 passed
- [ ] **Step 5:** `git init` 후 커밋 `feat: parse GitHub trending page`

### Task 2: 보낸 레포 기록(seen)

**Files:**
- Create: `src/seen.py`, `data/seen.json` (내용 `{}`)
- Test: `tests/test_seen.py`

**Interfaces:**
- Consumes: `Repo`
- Produces:
  - `load_seen(path: Path) -> dict[str, str]` (full_name → 처음 보낸 날짜 `YYYY-MM-DD`. 파일이 없거나 비어 있으면 `{}`)
  - `filter_new(repos: list[Repo], seen: dict[str, str]) -> list[Repo]` (순서 유지)
  - `mark_seen(seen: dict[str, str], repos: list[Repo], today: str) -> dict[str, str]` (새 dict 반환, 기존 날짜는 덮어쓰지 않음)
  - `save_seen(path: Path, seen: dict[str, str]) -> None` (UTF-8, `indent=2`, `sort_keys=True`, 끝에 줄바꿈)

- [ ] **Step 1: 테스트 작성** — `test_load_missing_file`(없는 경로 → `{}`), `test_load_empty_file`(빈 파일 → `{}`), `test_filter_new_keeps_order`(seen에 있는 레포 제외, 나머지 순서 유지), `test_mark_seen_keeps_first_date`(`{"a/b": "2026-12-01"}`에 a/b, c/d를 `2026-12-11`로 표시 → `{"a/b": "2026-12-01", "c/d": "2026-12-11"}`), `test_save_load_roundtrip`(tmp_path)
- [ ] **Step 2:** `pytest tests/test_seen.py -v` → FAIL
- [ ] **Step 3:** `src/seen.py` 구현
- [ ] **Step 4:** `pytest tests/test_seen.py -v` → 5 passed
- [ ] **Step 5:** 커밋 `feat: track already-sent repos`

### Task 3: 메시지 만들기 + 텔레그램 전송

**Files:**
- Create: `src/notify.py`
- Test: `tests/test_notify.py`

**Interfaces:**
- Consumes: `Repo`
- Produces:
  - `format_repo(repo: Repo) -> str`
  - `build_messages(repos: list[Repo], date: str, limit: int = 4096) -> list[str]`
  - `send_message(token: str, chat_id: str, text: str) -> None` (`https://api.telegram.org/bot{token}/sendMessage`에 POST, timeout 30초, `raise_for_status`. 예외 메시지에 토큰이 들어가지 않도록 URL 대신 상태 코드만 담은 `RuntimeError`로 다시 던진다)

`format_repo` 형식(모든 텍스트는 `html.escape`):
```
<b><a href="{url}">{full_name}</a></b>
{language} · ⭐ {stars:,} (+{stars_today:,})
{description}
```
언어가 없으면 `⭐ ...`로 시작한다. 설명이 없으면 셋째 줄을 생략한다.
`build_messages`: 첫 메시지 머리글은 `🔥 GitHub 트렌딩 새 레포 {n}개 ({date})`, 항목 사이는 빈 줄. 다음 항목을 붙이면 `limit`을 넘을 때 새 메시지를 시작한다. 레포가 0개면 `["오늘은 새 레포 없음"]`.

- [ ] **Step 1: 테스트 작성**
```python
def test_format_full():
    r = Repo("a/b", "https://github.com/a/b", "Tool", "Python", 21736, 832)
    assert format_repo(r) == '<b><a href="https://github.com/a/b">a/b</a></b>\nPython · ⭐ 21,736 (+832)\nTool'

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
    assert msgs[0].startswith("🔥 GitHub 트렌딩 새 레포 1개 (2026-12-11)")

def test_build_messages_splits_on_item_boundary():
    repos = [Repo(f"o/r{i}", f"https://github.com/o/r{i}", "d" * 300, "Go", 1, 1) for i in range(30)]
    msgs = build_messages(repos, "2026-12-11")
    assert len(msgs) > 1
    assert all(len(m) <= 4096 for m in msgs)
    assert sum(m.count("<b><a ") for m in msgs) == 30

def test_send_message_hides_token(monkeypatch):
    # requests.post를 가짜로 바꿔 500 응답을 돌려줌
    with pytest.raises(RuntimeError) as e:
        send_message("SECRET123", "1", "hi")
    assert "SECRET123" not in str(e.value)
```
- [ ] **Step 2:** `pytest tests/test_notify.py -v` → FAIL
- [ ] **Step 3:** `src/notify.py` 구현
- [ ] **Step 4:** `pytest tests/test_notify.py -v` → 7 passed
- [ ] **Step 5:** 커밋 `feat: format and send Telegram messages`

### Task 4: 실행 흐름 + workflow + README

**Files:**
- Create: `src/main.py`, `.github/workflows/trending.yml`, `README.md`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: Task 1~3의 모든 함수
- Produces:
  - `select(repos: list[Repo]) -> list[Repo]`: 필터를 끼울 자리. 지금은 그대로 반환한다(주석으로 용도 표시).
  - `run(today: str, seen_path: Path, fetch: Callable[[], str], send: Callable[[str], None]) -> int`: exit code 반환. 순서는 fetch → parse → (0개면 실패 경고 전송 후 1 반환) → filter_new → select → build_messages → 모두 send → 전부 성공하면 mark_seen/save_seen → 0 반환. send에서 예외가 나면 seen을 저장하지 않고 예외를 그대로 올린다.
  - `main()`: `python -m src.main [--dry-run]`. 날짜는 KST(`Asia/Seoul`) 기준. `--dry-run`이면 send 대신 stdout 출력(UTF-8), seen을 저장하지 않는다. dry-run이 아니면 환경변수 두 개가 없을 때 이름만 알려 주고 exit 2.

- [ ] **Step 1: 테스트 작성** — fixture HTML과 tmp_path seen 파일 사용:
  - `test_run_sends_and_records`: 빈 seen → send 호출 메시지들 안의 레포 12개, seen에 12개 저장, 반환 0
  - `test_run_second_time_no_new`: 같은 fixture로 두 번 실행 → 두 번째 send는 `["오늘은 새 레포 없음"]`
  - `test_run_parse_failure`: fetch가 `"<html></html>"` → send 1회(파싱 실패 경고 문구), 반환 1, seen 파일 변화 없음
  - `test_send_failure_keeps_seen`: send가 `RuntimeError` → `pytest.raises`, seen 파일 변화 없음
- [ ] **Step 2:** `pytest tests/test_main.py -v` → FAIL
- [ ] **Step 3:** `src/main.py` 구현
- [ ] **Step 4:** `pytest -v` → 전체 통과
- [ ] **Step 5: workflow 작성** — `ubuntu-latest`, `permissions: contents: write`, checkout → setup-python 3.12(pip cache) → `pip install -r requirements.txt` → `python -m src.main`(env는 secrets에서) → `data/seen.json`이 바뀌었을 때만 `github-actions[bot]` 이름으로 커밋/푸시. `concurrency` 그룹으로 동시 실행을 막는다.
- [ ] **Step 6: README 작성(한국어)** — ① @BotFather `/newbot`으로 토큰 받기 ② 봇에게 메시지를 보낸 뒤 `https://api.telegram.org/bot<토큰>/getUpdates`에서 `chat.id` 확인 ③ GitHub에 새 저장소 만들고 푸시 ④ Settings → Secrets and variables → Actions에 두 값 등록 ⑤ Actions 탭에서 수동 실행해 확인 ⑥ 로컬 미리보기 `python -m src.main --dry-run`. 필터를 붙이려면 `select()`를 고친다는 안내도 넣는다.
- [ ] **Step 7: 실제 동작 확인** — `python -m src.main --dry-run`으로 실제 트렌딩을 받아 메시지가 출력되고 `data/seen.json`이 그대로인지 확인한다. workflow YAML은 `python -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" .github/workflows/trending.yml`로 문법을 검사한다(PyYAML이 없으면 일회성으로 설치).
- [ ] **Step 8:** 커밋 `feat: daily workflow and setup guide`
