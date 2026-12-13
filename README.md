# GitHub 트렌딩 → 텔레그램 알림

매일 오전 8시 30분(한국 시간)에 GitHub 일간 트렌딩을 확인해서, **전에 보낸 적 없는 레포만** 텔레그램으로 보내 줍니다.
레포 설명은 한국어로 번역해서 보냅니다(무료 구글 번역, 실패하면 영어 원문 그대로).
보낸 레포는 `data/seen.json`에 기록되고, GitHub Actions가 알아서 커밋합니다.

메시지 예시:

```
🔥 GitHub Trend Automation Bot
새 레포 3개 · 2026-12-11

langbot-app/LangBot
Python · ⭐ 21,736 (+832)
채팅에서 작동하는 AI 에이전트 ...
```

## 설정 방법

### 1. 텔레그램 봇 만들기
1. 텔레그램에서 **@BotFather**를 찾아 `/newbot`을 보냅니다.
2. 봇 이름과 아이디(끝이 `bot`)를 정하면 **봇 토큰**을 줍니다. 비밀번호처럼 다루세요.

### 2. chat id 확인
1. 방금 만든 봇과 대화를 열고 아무 메시지나 보냅니다.
2. 브라우저에서 `https://api.telegram.org/bot<봇토큰>/getUpdates`를 엽니다.
3. 결과에서 `"chat":{"id": 123456789 ...}`의 숫자가 **chat id**입니다.

### 3. GitHub 저장소 만들고 올리기
GitHub에서 새 저장소를 만든 뒤 이 폴더를 푸시합니다.

```powershell
git remote add origin https://github.com/<내아이디>/<저장소이름>.git
git push -u origin main
```

### 4. Secrets 등록
저장소 **Settings → Secrets and variables → Actions → New repository secret**에서 두 개를 추가합니다.

| 이름 | 값 |
|---|---|
| `TELEGRAM_BOT_TOKEN` | 1단계의 봇 토큰 |
| `TELEGRAM_CHAT_ID` | 2단계의 chat id |

토큰을 코드나 파일에 직접 적지 마세요.

### 5. 수동 실행으로 확인
저장소 **Actions** 탭 → **GitHub Trending to Telegram** → **Run workflow**를 누르면 바로 메시지가 옵니다.
첫 실행에는 그날 트렌딩 전체가 한 번에 오고, 그 뒤로는 새 레포만 옵니다.

## 로컬에서 미리보기

```powershell
pip install -r requirements.txt
python -m src.main --dry-run
```

전송하지 않고, 기록도 바꾸지 않은 채 메시지를 화면에 출력합니다. 테스트는 `python -m pytest`로 돌립니다.

## 관심 분야만 받고 싶을 때
`src/main.py`의 `select()` 함수를 고치면 됩니다. 예를 들어 Python과 TypeScript만 받으려면:

```python
def select(repos):
    return [r for r in repos if r.language in {"Python", "TypeScript"}]
```

## 참고
- GitHub는 저장소에 60일 동안 활동이 없으면 예약 실행을 멈춥니다. 이 봇은 매일 `seen.json`을 커밋하므로 보통 문제가 없지만, 멈췄다면 Actions 탭에서 다시 켜 주세요.
- 트렌딩 페이지 구조가 바뀌어 레포를 하나도 못 읽으면 텔레그램으로 실패 경고가 오고, Actions 실행이 실패로 표시됩니다.

## 오류 보고서
만들면서 실제로 겪은 문제와 해결 과정을 기록해 두었습니다. 전체 목록은 [docs/오류보고서/INDEX.md](docs/오류보고서/INDEX.md)에 있습니다.

- [GitHub Actions 예약 실행이 한 번도 시작되지 않음](docs/오류보고서/2026-12-12_github-schedule-never-fired.md): cron-job.org 외부 알람과 하루 한 번만 보내는 장치로 우회
- [토큰 숨김 입력 실패와 GitHub 토큰 평문 노출](docs/오류보고서/2026-12-13_token-paste-exposed.md): 원인과 재발 방지 방법
