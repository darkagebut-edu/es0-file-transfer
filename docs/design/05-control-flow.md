# 05. 제어 흐름

## 1. 공통 명령 파이프라인

모든 명령은 같은 순서를 따른다.

```mermaid
flowchart TB
    A["argparse 파싱"] -->|실패| X2["E_INPUT, 종료 2"]
    A --> B["입력 검증 core/validate"]
    B -->|실패| X2
    B --> C["설정 로드: CLI > 환경변수 > config.ini > 기본값"]
    C -->|실패| X3["E_CONFIG, 종료 3"]
    C --> D{"--dry-run?"}
    D -->|"예, UI 불필요"| P["계획 계산"] --> OUT["stdout JSON, 종료 0"]
    D -->|아니오 또는 UI 읽기 필요| L["단일 실행 잠금"]
    L -->|실패| X9["E_BUSY, 종료 9"]
    L --> S["ensure_session"]
    S -->|실패| XS["E_LEGACY_* / E_AUTH"]
    S --> R["서비스 실행"]
    R --> V["사후 검증"]
    V --> G["감사 로그 기록"]
    G --> OUT
    R -->|예외| G2["감사 로그 기록"] --> ERR["stderr JSON, 종료코드"]
```

- `--dry-run`이 UI 읽기를 요구하는 명령: `receive`(목록 읽기), `settings set`(현재 값 읽기). 이 경우 잠금·세션은 잡지만 상태를 바꾸는 조작은 하지 않는다.
- `send --dry-run`, `clipboard --dry-run`, `setup * --dry-run`은 망간SW를 띄우지 않는다.
- 어떤 경로로 끝나든 잠금은 해제되고, 망간SW 프로세스는 종료하지 않는다 (D-06).

## 2. 세션 상태기계 (`adapters/uia/session.py`)

```mermaid
stateDiagram-v2
    [*] --> Probe
    Probe --> NotRunning: 프로세스 없음
    Probe --> Hung: 창 응답 없음 5초 이상
    Probe --> LoginWindow: FrmLogin 보임
    Probe --> MainReady: FrmFtcClientMain 보임
    Hung --> NotRunning: kill_hung_instance=true 이면 종료
    Hung --> [*]: false 이면 E_LEGACY_HUNG
    NotRunning --> Starting: 최소화 비활성으로 실행
    Starting --> LoginWindow: 30초 이내
    Starting --> [*]: 시간초과 E_LEGACY_LAUNCH
    LoginWindow --> LoggingIn: ID/PW 주입, 로그인 클릭
    LoggingIn --> MainReady: 메인 창 출현
    LoggingIn --> [*]: 오류 팝업 또는 시간초과 E_AUTH
    MainReady --> Ready: 남은 모달 팝업 정리, 창 모드 적용
    Ready --> [*]
```

창 모드 (`window_mode`, NFR-2):

| 값 | 동작 | 용도 |
|---|---|---|
| `minimized` (기본) | `SW_SHOWMINNOACTIVE`로 실행·유지 | 기본 |
| `offscreen` | 복원 상태로 화면 밖(-32000,-32000)으로 이동, 포커스 없음 | 최소화 상태에서 좌표 기반 클릭이 실패할 때 |
| `normal` | 보통 크기, 활성화하지 않음 | 디버깅 |

> M0 스파이크에서 `minimized` 상태로 전 기능이 동작하는지 먼저 실측한다. v2의 클릭은 UIA 사각형 → 화면 좌표 → 클라이언트 좌표 변환 방식이어서 최소화 상태에서 좌표가 무효일 수 있다. 실패하면 기본값을 `offscreen`으로 바꾼다 (위험 R1).

`SW_HIDE`는 쓰지 않는다. `IsWindowVisible` 기반 창 탐색이 모두 실패한다.

## 3. send 시퀀스

```mermaid
sequenceDiagram
    participant C as cli
    participant S as SendService
    participant D as UiaFtcDriver
    participant F as 망간SW
    C->>S: paths, title, desc, verify
    S->>S: 검증, 폴더 펼치기, 해시, TX_ID, 설명
    S->>D: ensure_session()
    D->>F: 실행/연결/로그인
    S->>D: send_to_me(files, title, desc)
    D->>F: 리본 "내게 보내기"
    D->>F: txtTitle, txtText 주입
    D->>F: btnFileOpenDialog → 파일 대화상자에 경로 주입 → 열기
    D->>F: gridAttachFile 행 수 확인
    alt 행 수 불일치
        D-->>S: E_ATTACH_MISMATCH
    end
    D->>F: btnSend → 확인 팝업 승인
    D->>F: FrmPackFilePop 소멸 대기
    opt verify
        S->>D: list_sent(limit=20)
        D->>F: 보낸 파일함 → 갱신 → 행 읽기
        S->>S: TX_ID 매칭, 결재 상태 판정
    end
    S-->>C: 결과 모델
```

- 망간SW가 오류 팝업(정책 차단 등)을 띄우면 팝업 문구를 읽어 `E_LEGACY_REJECTED`의 `details.popup_text`로 반환한다.
- 보낸 파일함에서 15초 내 TX_ID를 못 찾으면 송신은 성공, `verification.status = "not_found"`, 종료코드 0 + `warnings`에 기록 (재송신 유도 금지: 중복 송신 위험).
- 결재 상태 `rejected` → `E_VERIFY_REJECTED`, 종료 7.

## 4. receive 시퀀스

```mermaid
sequenceDiagram
    participant C as cli
    participant S as ReceiveService
    participant D as UiaFtcDriver
    participant R as infra.relocate
    C->>S: dest, filters, max, on_conflict, dry_run
    S->>D: ensure_session()
    S->>D: get_settings() → 다운로드 폴더
    S->>D: list_inbox(limit)
    S->>S: post_id/file_id 계산, 선별
    alt dry_run
        S-->>C: 후보 목록
    end
    loop 선별된 첨부
        S->>R: snapshot(다운로드 폴더)
        S->>D: download(post, attachment)
        S->>R: wait_new_file(name, timeout)
        S->>R: move(dest, on_conflict) + sha256
    end
    S-->>C: files[] (성공/실패 혼재 시 E_PARTIAL)
```

- 게시물 목록 범위: 받은 파일함 첫 페이지. 날짜 필터가 있으면 망간SW 검색 툴바(`dteFrom`, `dteTo`)에 날짜만 넣어 서버 측에서 좁힌 뒤 시각은 래퍼가 거른다. 정규식은 망간SW 검색창에 넣지 않는다(v2 버그 재발 방지).
- 첨부별로 다운로드→이동을 끝낸 뒤 다음으로 넘어간다. 실패한 첨부가 있어도 나머지는 계속한다.

## 5. settings / history / clipboard

| 명령 | 화면 이동 |
|---|---|
| `settings get` | 리본 "정보 변경" → FrmModify → 세션 탭 값 읽기 → 다운로드 경로 탭 값 읽기 → "닫기" |
| `settings set` | 위와 같이 읽기 → 값 주입 → "수정" → 확인 팝업 → 다시 읽어 변경 확인 |
| `history` | 좌측 "보낸 파일함" → 갱신 → 그리드 행을 Y좌표 순으로 읽기 (필요 시 행 클릭해 결재 상세) |
| `clipboard` | 클립보드 설정 → 리본 "클립보드 보내기" → 확인/완료 팝업 처리 |

## 6. 팝업 처리 공통 규칙

- 대상: 망간SW 프로세스 PID 소유의 `#32770` 및 DevExpress 메시지 박스.
- 처리 전 팝업 본문을 읽어 로그에 남긴다.
- 허용 버튼 목록(`확인`, `예`, `OK`, `닫기`)만 누른다. 모르는 팝업은 누르지 않고 `E_UI_UNEXPECTED_POPUP`으로 중단하고 본문을 `details`에 담는다.

## 7. setup install 흐름

```mermaid
flowchart LR
    A["--target 해석"] --> B["대상 하네스 경로 탐지"]
    B --> C["복사 계획: exe, SKILL.md, references"]
    B --> D["권한 계획: 설정 파일 diff"]
    C --> E{"--dry-run?"}
    D --> E
    E -->|예| O["계획 JSON"]
    E -->|아니오| F["설정 파일 백업"] --> G["복사 + 권한 병합 (멱등)"] --> H["재검사"] --> O2["결과 JSON"]
```

멱등성: 같은 명령을 두 번 실행해도 권한 항목이 중복 추가되지 않는다. config.ini는 이 명령이 건드리지 않는다.
