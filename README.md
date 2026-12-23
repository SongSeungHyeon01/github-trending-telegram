# 🔥 GitHub Trend Automation Bot

[![Tests](https://github.com/SongSeungHyeon01/github-trending-telegram/actions/workflows/tests.yml/badge.svg)](https://github.com/SongSeungHyeon01/github-trending-telegram/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-automation-2088FF?logo=githubactions&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot_API-26A5E4?logo=telegram&logoColor=white)

매일 아침 GitHub 트렌딩에서 **처음 보는 레포만** 골라, 설명을 **한국어로 번역해** 텔레그램으로 보내 주는 자동화 봇입니다.

새로 뜨는 개발 도구를 놓치지 않고, 같은 레포가 반복해서 와서 알림을 무시하게 되는 일을 막는 것이 목표입니다. 서버 없이 GitHub Actions와 무료 서비스만으로 운영됩니다.

<img src="docs/images/telegram-example.png" alt="텔레그램으로 받은 실제 알림 화면" width="420">

## 주요 기능

| 기능 | 설명 |
|---|---|
| 새 레포만 전송 | 보낸 레포를 `data/seen.json`에 기록하고, 이미 보낸 레포는 건너뜁니다 |
| 한국어 번역 | 레포 설명을 한국어로 번역합니다. 자주 틀리는 개발 용어(에이전트, 스킬 등)는 바로잡고, 번역이 실패하면 다시 시도한 뒤 원문을 그대로 보냅니다 |
| 짧은 설명 보완 | 설명이 없거나 40자보다 짧으면 README의 소개 문장을 덧붙입니다 |
| 하루 한 번 보장 | 여러 번 실행돼도 알림은 하루 한 번만 갑니다 (`data/last_sent.txt`) |
| 새벽 알림 방지 | GitHub 예비 예약이 늦게 돌아 08:30 전에 실행되면 보내지 않습니다 |
| 실패 시 재전송 | 텔레그램 전송이 실패하면 기록을 남기지 않아, 다음 실행에서 다시 보냅니다 |
| 이상 감지 | 트렌딩 페이지 구조가 바뀌어 레포를 하나도 못 읽으면 경고 메시지를 보냅니다 |
| 부적절한 레포 제외 | 이름·설명에 성인 콘텐츠 관련 단어가 있는 레포는 보내지 않습니다 (`src/filters.py`) |
| 필터 확장 지점 | `select()` 함수에 조건을 더하면 관심 언어·분야만 받을 수 있습니다 |

## 동작 구조

```mermaid
flowchart LR
    A[cron-job.org<br/>매일 08:30 KST] -->|workflow_dispatch API| B[GitHub Actions]
    B --> C[트렌딩 페이지 수집<br/>trending.py]
    C --> D[새 레포만 고르기<br/>seen.py]
    D --> R[짧은 설명 보완<br/>readme.py]
    R --> E[한국어 번역<br/>translate.py]
    E --> F[메시지 작성·전송<br/>notify.py]
    F --> G[(Telegram)]
    F --> H[기록 커밋<br/>seen.json · last_sent.txt]
```

| 파일 | 역할 |
|---|---|
| `src/trending.py` | 트렌딩 페이지 HTML을 파싱해 레포 목록으로 변환 |
| `src/seen.py` | 보낸 레포 기록 읽기·쓰기, 새 레포 골라내기 |
| `src/filters.py` | 성인·부적절한 레포 판별 (단어 경계로 찾아 Essex, Java 같은 정상 단어는 통과) |
| `src/readme.py` | 짧은 설명에 덧붙일 README 소개 문장 찾기 |
| `src/translate.py` | 설명 번역 (실패하면 `None`을 돌려줘 원문 사용) |
| `src/notify.py` | HTML 이스케이프, 4096자 단위 메시지 분할, 텔레그램 전송 |
| `src/main.py` | 전체 흐름 연결, 하루 한 번 장치, `--dry-run` 미리보기 |

## 설계에서 신경 쓴 점

- **멱등성(여러 번 실행해도 결과가 같음)**: 실행 경로가 여러 개라도(외부 알람, GitHub 예약, 수동 실행) 알림은 하루 한 번만 갑니다. 실행 경로를 늘려서 안정성을 높일 수 있는 이유입니다.
- **실패해도 데이터가 꼬이지 않는 순서**: 모든 메시지 전송이 성공한 뒤에만 기록을 저장합니다. 중간에 실패하면 다음 실행에서 다시 보냅니다.
- **비밀값 보호**: 봇 토큰은 GitHub Secrets에만 둡니다. 텔레그램 API 오류가 나도 예외 메시지에 토큰이 담긴 URL이 들어가지 않게 했습니다(`raise ... from None`). 설정 스크립트는 토큰을 숨김 입력으로 받고, 파일에 저장하지 않습니다.
- **외부 서비스 장애 대비**: 무료 번역은 비공식 경로라 언제든 막힐 수 있습니다. 그래서 실패해도 알림 자체는 원문으로 계속 갑니다.
- **네트워크 없는 테스트**: 실제 트렌딩 페이지를 저장한 샘플 HTML과 가짜 전송 함수로 테스트해서, 테스트가 외부 상태에 흔들리지 않습니다.

## 트러블슈팅

실제로 겪은 문제와 해결 과정을 [오류 보고서](docs/오류보고서/INDEX.md)로 남겼습니다.

### GitHub Actions 예약 실행이 한 번도 시작되지 않은 문제
- **증상**: `schedule`(cron)로 매일 실행하도록 했지만 알림이 오지 않았습니다.
- **조사**: 처음엔 정각 부하로 인한 지연으로 보고 시간을 옮겼지만 해결되지 않았습니다. 실행 기록을 event 종류별로 보니 `schedule` 실행이 **한 번도 없었습니다.** 파일 인코딩, 문법, 워크플로 활성화 상태, 권한, 기본 브랜치를 하나씩 확인해 모두 정상임을 확인했습니다.
- **해결**: GitHub 예약에만 의존하지 않도록 cron-job.org가 GitHub API로 직접 실행하게 바꿨습니다. 이때 중복 알림이 생기지 않도록 하루 한 번 장치를 넣고, 두 번 실행해서 두 번째가 건너뛰는 것을 확인했습니다.
- **배운 점**: "늦게 온다"와 "아예 안 돈다"를 구분하려면 **실행 기록부터** 봐야 합니다. 정해진 시각이 중요한 작업은 실행 경로를 이중화하고, 작업을 멱등하게 만듭니다.
- 자세히: [보고서](docs/오류보고서/2026-12-12_github-schedule-never-fired.md)

### 그 밖에
- [토큰 숨김 입력 실패와 토큰 노출](docs/오류보고서/2026-12-13_token-paste-exposed.md): 숨김 입력에 잘못된 값이 들어간 원인을 입력 길이로 찾아냈습니다. 노출된 토큰은 폐기하고 다시 발급했습니다.
- 리뷰에서 찾은 문제: git이 아직 추적하지 않는 기록 파일은 `git diff`로 감지되지 않아, 같은 레포가 매일 다시 올 수 있었습니다. `git status --porcelain`으로 고치고 임시 저장소에서 확인했습니다.

## 테스트

```powershell
pip install -r requirements.txt
python -m pytest -q
```

테스트 73개가 파싱, 중복 제거, 메시지 분할, HTML 이스케이프, 토큰 숨김, 번역 실패·용어 보정 처리, README 소개 문장 추출, 하루 한 번 장치, 새벽 알림 방지, 부적절한 레포 필터를 검증합니다. 코드를 올릴 때마다 GitHub Actions에서 자동으로 실행됩니다.

## 직접 써 보기

1. **텔레그램 봇 만들기**: 텔레그램에서 `@BotFather`에게 `/newbot`을 보내 봇 토큰을 받고, 만든 봇에게 아무 메시지나 보냅니다.
2. **저장소 준비**: 이 저장소를 fork하거나 복제해서 내 GitHub에 올리고, `data/seen.json`을 `{}`로, `data/last_sent.txt`를 빈 파일로 비웁니다.
3. **텔레그램 연결**: `scripts/setup-telegram.ps1`을 실행해 토큰을 숨김 입력으로 넣습니다. chat id 찾기, 테스트 메시지 전송, GitHub Secrets 등록(`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`)까지 자동으로 합니다.
4. **매일 실행 연결**: GitHub에서 이 저장소에만 **Actions: Read and write** 권한을 준 fine-grained 토큰을 만들고, [cron-job.org](https://console.cron-job.org)에서 API 키를 만듭니다. 그다음 `scripts/setup-cron.ps1`을 실행해 두 값을 넣으면 매일 08:30 알람이 등록됩니다.
5. **확인**: Actions 탭에서 **GitHub Trending to Telegram → Run workflow**를 누르면 바로 메시지가 옵니다.

로컬에서는 전송 없이 메시지만 미리 볼 수 있습니다.

```powershell
python -m src.main --dry-run
```

관심 언어만 받으려면 `src/main.py`의 `select()`를 고칩니다.

```python
def select(repos):
    return [r for r in repos if not is_blocked(r) and r.language in {"Python", "TypeScript"}]
```

## 기술 스택

Python 3.12 · requests · BeautifulSoup4 · pytest · GitHub Actions · Telegram Bot API · cron-job.org

## 문서

- [설계 문서](docs/2026-12-11-github-trending-telegram-design.md): 목표, 비목표, 접근 방식 비교
- [구현 계획](docs/superpowers/plans/2026-12-11-github-trending-telegram.md): 작업 단위와 테스트 계획
- [오류 보고서](docs/오류보고서/INDEX.md)
