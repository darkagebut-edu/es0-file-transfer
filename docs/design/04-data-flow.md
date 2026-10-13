# 04. 데이터 흐름도

## 1. 전체 (DFD Level 0)

```mermaid
flowchart LR
    Agent["에이전트"]
    W(("래퍼"))
    FTC["망간SW"]
    SRV["망간 서버"]
    SRC[("송신 원본 파일")]
    DL[("망간SW 다운로드 폴더")]
    DEST[("수신 목적지 --dest")]
    CFG[("config.ini")]
    LOG[("감사 로그 JSONL")]
    CLIP[("OS 클립보드")]

    Agent -- "인자" --> W
    W -- "JSON" --> Agent
    CFG -- "계정, 프로필, 정책" --> W
    W -- "실행 기록" --> LOG
    SRC -- "경로 검증, 해시" --> W
    W -- "경로 주입" --> FTC
    W -- "텍스트" --> CLIP
    CLIP --> FTC
    FTC <-->|"업로드 / 다운로드"| SRV
    FTC -- "내려받기" --> DL
    DL -- "이동" --> W
    W -- "파일" --> DEST
```

래퍼는 파일 내용을 읽거나 바꾸지 않는다. 읽는 것은 크기와 SHA-256뿐이다.

## 2. 송신 데이터 흐름

```mermaid
flowchart LR
    P["인자: 경로 목록"] --> V["검증: 존재, 제어문자, 와일드카드"]
    V --> E["폴더 펼치기 → 파일 목록"]
    E --> H["크기 + SHA-256 계산"]
    E --> T["TX_ID 제목 + 1줄 설명 생성"]
    T --> U["망간SW 송신 팝업: 제목, 내용, 파일 경로 주입"]
    E --> U
    U --> S["망간 서버 업로드"]
    S --> R["보낸 파일함: TX_ID 행의 결재 상태"]
    R --> O["stdout JSON: tx_id, files, verification"]
    H --> O
```

| 데이터 | 생성 | 저장/전달 | 비고 |
|---|---|---|---|
| 경로 목록 | 에이전트 | 인자 | 절대경로 권장. 상대경로는 cwd 기준으로 풀어 결과에 절대경로로 표시 |
| TX_ID | 래퍼 | 망간SW 제목 → 서버 → 수신측 제목 | 수신측 `--title-contains`로 추적 |
| 1줄 설명 | 래퍼 | 망간SW 내용란 | 업무망→인터넷망 송신 시 필수 |
| 파일 해시 | 래퍼 | stdout, 감사 로그 | 수신측 해시와 대조 가능 |

## 3. 수신 데이터 흐름

```mermaid
flowchart TB
    I["인자: --dest(선택), 필터, --max"] --> G["망간SW 설정에서 다운로드 폴더 읽기"]
    G --> L["받은 파일함 목록 + 첨부 메타 읽기"]
    L --> K["post_id / file_id 계산"]
    K --> SEL["선별: 필터, 다운로드 횟수, 한도, --max"]
    SEL -->|"--dry-run"| OUT1["stdout: 후보 목록"]
    SEL --> SNAP["다운로드 폴더 스냅샷"]
    SNAP --> D["첨부별 다운로드 클릭"]
    D --> W8["새 파일 감지 + 크기 안정화 대기"]
    W8 --> MV["목적지 다르면 --dest로 이동 (동일/생략 시 이동 생략)"]
    MV --> HS["크기 + SHA-256"]
    HS --> OUT2["stdout: files[] 판정, 최종 경로, 해시"]
```

선별 규칙 (`core/selection.py`):

| 조건 | 대상 |
|---|---|
| 필터 없음 | `download_count == 0` 인 첨부 |
| 필터 있음 (`--since`, `--until`, `--name-regex`, `--title-contains`, `--id` 중 1개 이상) | 모든 필터를 AND로 만족하는 첨부 (횟수 무관) |
| 공통 제외 | `download_count >= download_limit` → skip, 사유 `limit_reached` |
| 공통 상한 | 선별 결과가 `--max`를 넘으면 최신순으로 자르고 나머지는 skip, 사유 `max_exceeded` |

새 파일 감지: 다운로드 전 폴더 목록과 비교해 새로 생긴 파일 중 이름이 첨부 파일명과 같은 것(망간SW가 붙이는 `(1)` 같은 접미사 허용)을 찾는다. 크기가 1초 간격 2회 같으면 완료로 본다. 제한 시간 내에 못 찾으면 해당 첨부만 실패 처리(`E_PARTIAL`). `--dest`가 지정되지 않았거나 다운로드 폴더와 동일하면 파일 이동을 생략하고 다운로드 위치에서 제자리 해시·크기를 산출한다.

## 4. 클립보드 데이터 흐름

`--text` / `--text-file` → 길이·제어문자 검증 → Win32 `CF_UNICODETEXT`로 OS 클립보드 설정 → 망간SW "클립보드 보내기" → 완료 팝업 확인. `--from-os`는 클립보드를 건드리지 않는다. 결과에는 텍스트 원문 대신 길이와 SHA-256만 담는다.

## 5. 설정·로그 데이터

| 저장소 | 경로 | 쓰는 쪽 | 읽는 쪽 | 비고 |
|---|---|---|---|---|
| config.ini | `%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini` | 사용자, `setup config` | 래퍼 | 평문 계정 포함. 하네스 폴더 밖에 있어 업그레이드 시 보존 |
| 감사 로그 | `...\logs\YYYY-MM.jsonl` | 래퍼 | 사용자, 에이전트 | 비밀번호·클립보드 원문 미기록 |
| UI 덤프 | `doctor --dump-ui` 인자 경로 | 래퍼 | 개발자 | 화면의 개인정보(이름·ID)가 포함될 수 있음 |
| 하네스 설정 백업 | 원본 옆 `*.es0bak-YYYYMMDDHHMMSS` | `setup install` | 사용자 | 권한 등록 전 자동 백업 |

감사 로그 1줄 예:

```json
{"ts":"2026-10-12T14:05:40+09:00","run_id":"r-7f3a","command":"send","args":{"paths":["D:\\work\\a.csv"],"desc":"..."},"outcome":"ok","exit_code":0,"tx_id":"망간전송 자동화 - 2026-10-12 14:05:33","files":[{"path":"D:\\work\\a.csv","size":1234,"sha256":"..."}],"duration_ms":61234}
```
