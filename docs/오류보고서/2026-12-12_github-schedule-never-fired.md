# GitHub Actions 예약 실행(schedule)이 한 번도 시작되지 않아 매일 알림이 오지 않음

- **발생 시각**: 2026-12-12 (12-13에 재발 확인)
- **위치**: `.github/workflows/trending.yml` (`on.schedule`), GitHub Actions
- **상태**: 우회함 (외부 알람 cron-job.org로 실행. 12-14 08:30 첫 실행은 아직 미확인)

## 증상
- 12-12 오전 9시(cron `0 0 * * *`, UTC 00:00) 알림이 오지 않았다. 09:57 KST에 확인했을 때 Actions 실행 기록에는 수동 실행(`workflow_dispatch`) 1건만 있고 `schedule` 실행은 없었다.
- 예약 시간을 08:30(cron `30 23 * * *`)으로 바꾼 뒤에도 12-13 아침 알림이 오지 않았다. 12:17 KST 기준 실행 기록은 `workflow_dispatch` 2건뿐이고, event가 `schedule`인 실행은 저장소가 생긴 뒤 **한 번도 없었다.**

## 원인 조사
| 가설 | 확인 방법 | 결과 |
|---|---|---|
| 정각(UTC 00:00) 부하로 실행이 늦어짐 | 08:30으로 옮긴 뒤 다음 날 확인 | **아니었다.** 늦게라도 실행된 기록이 없음 |
| 워크플로 파일 문법·인코딩 문제 (BOM, CRLF) | GitHub에 올라간 파일 바이트를 `od -c`로 확인, PyYAML로 파싱 | 정상 (BOM·CR 없음, `schedule` 키 인식) |
| 워크플로가 비활성화됨 | `gh api .../actions/workflows` | `active` |
| 저장소 Actions 권한 꺼짐 | `gh api .../actions/permissions` | `enabled: true`, `allowed_actions: all` |
| 기본 브랜치가 아닌 곳에 예약이 있음 | 기본 브랜치 확인 | `main`, 예약도 `main`에 있음 |
| 새로 만든 계정이라 제한됨 | `gh api user` | 2023년 가입 계정 |
| 코드(파싱·전송) 문제 | 같은 시점의 수동 실행 결과 | 수동 실행은 매번 성공 → 코드 문제 아님 |

## 근본 원인
**미확인 (GitHub 쪽 문제).** 이 저장소의 설정·파일·권한으로는 원인을 찾지 못했다. 유력한 가설은 GitHub가 이 저장소의 예약을 등록하지 않았거나 실행 대기열에서 빠뜨린 것이다. GitHub는 문서에서 예약 실행이 지연되거나 빠질 수 있다고 안내하며, 정해진 시각 실행을 보장하지 않는다.

## 해결 방법
1. **외부 알람을 주 실행 경로로 사용**: cron-job.org가 매일 08:30(Asia/Seoul)에 GitHub API `POST /repos/{owner}/{repo}/actions/workflows/trending.yml/dispatches`를 호출한다. 호출에 쓰는 GitHub 토큰은 이 저장소 하나, Actions 읽기·쓰기 권한만 가진 fine-grained 토큰이다. 설정은 `scripts/setup-cron.ps1`로 했다. 호출이 실패하면 cron-job.org가 이메일로 알려 준다.
2. **하루 한 번만 보내기**: `src/main.py`의 `run()`이 보낸 날짜를 `data/last_sent.txt`에 기록하고, 같은 날 다시 실행되면 보내지 않는다. 2026-12-13에 실제로 두 번 실행해서 두 번째는 "이미 보냈어요. 건너뜁니다."로 끝나는 것을 확인했다.
3. **GitHub 예약은 예비로 유지**: 08:30, 10:17(KST) 두 개를 남겼다. 돌면 좋고, 안 돌아도 외부 알람이 실행한다.

## 재발 방지
- 정해진 시각이 중요한 작업은 GitHub `schedule`에만 의존하지 않는다. 외부 트리거를 두고, 작업 자체는 여러 번 실행돼도 안전하게(멱등) 만든다.
- 알림이 안 오면 먼저 `gh run list --json event`로 **실행 자체가 있었는지**부터 본다. 실행이 없으면 트리거 문제이고, 실행이 있는데 실패했으면 코드 문제다.
- 남은 확인: 2026-12-14 08:30 cron-job.org 첫 실행 결과. 확인되면 이 보고서의 상태를 "해결됨"으로 바꾼다.
