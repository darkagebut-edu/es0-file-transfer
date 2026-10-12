# 02. 사용자 시나리오

## 1. 행위자

| 행위자 | 위치 | 역할 |
|---|---|---|
| 사용자(인간) | 양쪽 망 | 자연어로 지시. config.ini에 계정 입력. 래퍼를 직접 호출하지 않는다 |
| 인터넷망 에이전트 | 인터넷망 PC | Antigravity, Claude Code. 자연어를 구조화 인자로 바꿔 래퍼 호출 |
| 업무망 에이전트 | 업무망 PC | opencode. 역할은 위와 같음 |
| 래퍼 | 양쪽 PC | `es0-file-transfer.exe`. 레거시의 유일한 창구 |
| 망간SW | 양쪽 PC | 레거시 GUI 클라이언트 |
| 망간 서버 | 망 경계 | 결재·중계. 래퍼는 직접 접근하지 않는다 |

## 2. 전체 흐름

```mermaid
sequenceDiagram
    actor H as 사용자
    participant A as 에이전트
    participant W as 래퍼
    participant L as 망간SW
    H->>A: 자연어 지시
    A->>A: 자연어 → ISO 시각 / 정규식 / 경로
    A->>W: CLI 인자 (--dry-run 먼저)
    W-->>A: JSON (대상 목록)
    A->>W: CLI 인자 (실행)
    W->>L: UI 자동화
    L-->>W: 화면 상태
    W-->>A: JSON 결과 / stderr 오류 + 종료코드
    A-->>H: 요약 보고
```

## 3. 시나리오

### UC-01 분석 결과를 업무망으로 보내기 (인터넷망)

- 사용자: "오늘 만든 보고서랑 CSV 업무망으로 보내줘"
- 에이전트:
  1. 작업 폴더에서 대상 파일을 확인하고 절대경로 목록을 만든다.
  2. `es0-file-transfer.exe send "D:\work\report.pdf" "D:\work\data.csv" --dry-run` → 파일 2개, 제목·설명 확인.
  3. `es0-file-transfer.exe send "D:\work\report.pdf" "D:\work\data.csv"`
  4. 결과 `data.tx_id`, `data.verification.status`를 사용자에게 보고.
- 성공 조건: 종료코드 0, `verification.status`가 `approved` 또는 `pending`.

### UC-02 업무망에서 특정 파일 받기 (업무망, opencode)

- 사용자: "아까 1시쯤 보낸 기상 csv 받아서 D:\data에 넣어줘" (현재 2026-10-12 14:20)
- 에이전트:
  1. "1시쯤" → `--since 2026-10-12T12:50 --until 2026-10-12T13:10`, "기상 csv" → `--name-regex "weather.*\.csv$"` 로 변환. 래퍼는 자연어를 받지 않는다.
  2. `receive --dest "D:\data" --since ... --until ... --name-regex ... --dry-run` → 후보 목록과 `file_id`.
  3. 후보가 의도와 맞으면 같은 인자로 실행하거나 `--id <file_id>`로 좁혀 실행.
- 성공 조건: 종료코드 0, `data.files[].final_path` 존재, SHA-256 기록.

### UC-03 망간 왕복 (인터넷망 송신 → 업무망 수신)

1. 인터넷망 에이전트가 UC-01로 송신, TX_ID를 사용자에게 알려준다.
2. 사용자가 업무망에서 opencode에게 "TX_ID ○○ 받아줘" 지시.
3. 업무망 에이전트가 `receive --dest ... --title-contains "2026-10-12 14:05:33"` 실행.

### UC-04 텍스트 보내기

- 사용자: "이 요약 업무망 클립보드로 보내줘"
- 에이전트: 텍스트를 임시 UTF-8 파일로 저장 후 `clipboard --text-file "C:\...\summary.txt"` (따옴표·줄바꿈 문제를 피하려고 파일 경로 방식 권장).

### UC-05 세션 연장·다운로드 경로 확인

- `settings get` → 현재 값. `settings set --session-timeout 999 --dry-run` → 변경 예정 값 확인 → 실행.

### UC-06 송신 결과 확인

- 사용자: "어제 보낸 거 반려됐는지 봐줘"
- 에이전트: `history --since 2026-10-11 --limit 20 --fields title,sent_at,status`.

### UC-07 최초 설치 (인터넷망)

1. 사용자가 릴리스 zip을 풀고 에이전트에게 "설치해줘".
2. 에이전트: `es0-file-transfer.exe setup config --auto-detect --profile internet` → config.ini 경로 반환.
3. 에이전트가 사용자에게 config.ini 경로를 링크로 안내. 사용자가 `user_id`, `user_pw`를 직접 입력. 에이전트는 비밀번호를 묻거나 읽지 않는다.
4. `setup install --target all --dry-run` → 복사·권한 등록 계획 확인 → 실행.
5. `doctor` → 전 항목 ok 확인.

### UC-08 업무망 설치와 화면 차이 대응

1. 사용자가 기존 반입 절차로 zip을 업무망에 옮긴다.
2. opencode: `setup config --auto-detect --profile intranet`, 사용자 계정 입력, `setup install --target opencode`, `doctor`.
3. 명령이 `E_UI_NOT_FOUND`로 실패하면 `doctor --dump-ui "D:\dump\intranet.json"`으로 UI 트리를 저장.
4. 덤프와 오류 JSON을 인터넷망 개발 환경으로 가져와 `intranet` 프로필을 고치고 exe를 다시 빌드해 반입한다.

### UC-09 오류 복구

| 오류 | 에이전트 행동 |
|---|---|
| `E_BUSY` (종료코드 9) | `error.retry_after_sec` 후 1회 재시도 |
| `E_AUTH` (5) | 재시도하지 않고 사용자에게 config.ini 계정 확인 요청 |
| `E_UI_TIMEOUT` (6) | 1회 재시도. 반복되면 `doctor` 실행 후 보고 |
| `E_INPUT` (2) | `error.hint`대로 인자를 고쳐 재호출 |
| `E_PARTIAL` (8) | stdout 결과에서 실패 항목만 골라 `--id`로 재시도 |

### UC-10 업그레이드

1. 새 zip으로 `setup install --target all` 재실행.
2. config.ini는 하네스 폴더 밖(`%LOCALAPPDATA%`)에 있으므로 덮어써지지 않는다.
3. `version`, `doctor`로 확인.
