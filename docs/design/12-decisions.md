# 12. 결정 기록 (ADR)

2026-10-12 설계 인터뷰에서 사용자와 확정한 결정. 바꿀 때는 기존 항목을 지우지 않고 `대체됨: D-xx`를 표시한 새 항목을 추가한다.

## 1. 사용자 확정 결정

| ID | 주제 | 결정 | 비고 |
|---|---|---|---|
| D-01 | 기능 범위 | send, receive, clipboard, settings, history, doctor/setup, 하네스 권한 자동 등록. **수신 팝업 데몬 제외** | |
| D-02 | 저장소 | 새 저장소. 현재는 PC 로컬 git만, GitHub 배포 고려 안 함 | 기존 rda-file-transfer는 폐기 |
| D-03 | 라이선스 | MIT | |
| D-04 | 기술스택 | Python 3.12 + pywinauto(UIA) + uv + PyInstaller onefile | |
| D-05 | 계정 보관 | config.ini 평문 (git 제외). 암호화는 후속 개선 | "되는 기능 위주" |
| D-06 | 망간SW 프로세스 | 최소화 실행, 작업 후 종료하지 않고 유지 | 다음 호출 로그인 생략 |
| D-07 | 입출력 | agent.md §4 그대로: stdout JSON 1개, stderr JSON + 종료코드, 사람용 출력 없음, `schema`, `--dry-run` | |
| D-08 | 하네스 | Antigravity, Claude Code, opencode | opencode는 업무망 에이전트 |
| D-09 | 업무망 | 양쪽 망 같은 exe. 업무망 UI는 미묘하게 다르므로 실행하며 보완 | v2 exe 업무망 동작 실적 있음 |
| D-10 | 브랜드·이름 | ES0 브랜드. 저장소·폴더 `ES0-file-transfer`, 스킬 name `es0-file-transfer`, CLI `es0-file-transfer.exe` | 스킬 규격상 name은 소문자 |
| D-11 | 위치 | `D:\02. Anti_Gravity\ES0-file-transfer` | |
| D-12 | 버전 | SemVer 0.1.0 시작, `pyproject.toml` 단일 원천, 배포 문서에 버전 미기재, 테스트로 검사 | v2 동기화 부담 제거 |
| D-13 | 테스트 | 단위 / 계약(가짜 드라이버) / 실측(live) 3계층, ruff, mypy, pre-commit | |
| D-14 | 수신 정책 | `--dest` 선택(기본: 망간SW 다운로드 폴더 유지), 필터 없으면 0회만, 필터 있으면 횟수 무관(한도 도달 skip), ISO 8601 시각, `--on-conflict`, `--max 20`, `--dry-run` | |
| D-15 | 송신 정책 | 차단 확장자 검사는 망간SW에 맡김. TX_ID `망간전송 자동화 - YYYY-MM-DD HH:MM:SS` 유지 | |
| D-16 | 망별 UI 차이 | 코드에 `internet`/`intranet` 프로필, config에서 선택 | 외부 셀렉터 파일 방식 기각 |
| D-17 | Git 운영 | main + 짧은 작업 브랜치, Conventional Commits, `vX.Y.Z` 태그, 산출물 미커밋, 원격 없음 | |
| D-18 | v2 UI 분석 자료 | 식별자 비교표(`ui-diff-intranet.md`)만 보존하고, 개인 식별정보가 포함될 수 있는 원본 UI 덤프·스크린샷은 전량 삭제·비식별화 완료 | 개인정보 노출 원천 차단 (R11) |

## 2. 설계자 가정 (사용자 확인 전, 반대 의견 있으면 수정)

| ID | 가정 | 근거 |
|---|---|---|
| A-01 | 송신 후 보낸 파일함 확인은 기본 켜짐(`--no-verify`로 끔) | v2 기본 동작 유지 |
| A-02 | 경로 와일드카드(`*`, `?`) 미지원. 폴더 지정 또는 에이전트가 파일을 나열 | P1 엄격 입력, 셸 확장 차이로 인한 오입력 방지 |
| A-03 | 비밀번호 변경·클립보드 단축키·다운로드 폴더 열기·새로 보내기 제외 | 에이전트에게 불필요하거나 계정 보안 영역 |
| A-04 | config.ini 위치는 `%LOCALAPPDATA%\ES0\es0-file-transfer\` | v2 설치 시 계정 소실 버그의 구조적 해결, 하네스 3종 공유 |
| A-05 | `kill_hung_instance=true` 기본: 응답 없는 망간SW는 자동 종료 후 재실행 | v2.2.3에서 실제 문제 해결에 쓰인 동작 |
| A-06 | `--force` 대신 필터(`--since` 등)·`--id`로 재다운로드 | 같은 효과를 명시적 대상 지정으로 달성 |
| A-07 | 수신 대상은 받은 파일함 첫 페이지 범위 | v2 실측 범위. 페이지 넘김은 필요 시 추가 |
| A-08 | 송신 검증에서 TX_ID 미발견은 성공(`not_found`) + 경고 | 중복 송신 방지 (R13) |
| A-09 | 모델·스키마에 pydantic v2 사용 | JSON Schema 자동 생성 (P7) |
| A-10 | 래퍼 동시 실행 금지(명명된 뮤텍스) | 망간SW 창 하나를 두 프로세스가 조작하면 실패 |

## 3. 미결 사항

| ID | 내용 | 결정 시점 |
|---|---|---|
| O-01 | 기본 창 모드(`minimized`/`offscreen`) | M0 스파이크 |
| O-02 | Claude Code·opencode 권한 규칙 정확한 형식 | M6 |
| O-03 | opencode 스킬 설치 경로 | M6 (업무망 확인) |
| O-04 | 업무망 프로필 실제 차이 | M7 |
| O-05 | GitHub 공개 시점·저장소 이름 | 사용자 |
