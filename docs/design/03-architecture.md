# 03. 아키텍처

## 1. 개념도 (인간 - 에이전트 - 래퍼(레거시))

```mermaid
flowchart LR
    Human((인간)) -- "자연어" --> Agent{"에이전트"}
    subgraph Wrapper ["래퍼 es0-file-transfer.exe"]
        direction TB
        Gate["CLI 창구"]
        Legacy[("망간SW")]
        Gate -- "UI 자동화" --> Legacy
        Legacy -.-> Gate
    end
    Agent -- "구조화 인자" --> Gate
    Gate -- "JSON / 종료코드" --> Agent
```

규칙:
- 자연어 해석은 에이전트만 한다. 래퍼에는 자연어 처리 코드가 없다.
- 에이전트는 망간SW를 직접 조작하지 않는다. 래퍼만 조작한다.
- 래퍼는 판단하지 않는다. 받은 인자를 검증하고, 정해진 정책대로 실행하고, 사실을 반환한다.

## 2. 계층 구조

```mermaid
flowchart TB
    CLI["cli: 인자 파싱, 출력 봉투, 종료코드"]
    SVC["services: 명령별 유스케이스"]
    CORE["core: 검증, 필터, ID, 모델 (순수 로직)"]
    PORT["ports: FtcDriver 인터페이스"]
    UIA["adapters.uia: pywinauto 구현 + 프로필"]
    FAKE["adapters.fake: 테스트용 가짜 드라이버"]
    INFRA["infra: 설정, 로그, 잠금, 파일이동, 하네스"]
    CLI --> SVC
    SVC --> CORE
    SVC --> PORT
    SVC --> INFRA
    UIA -. 구현 .-> PORT
    FAKE -. 구현 .-> PORT
```

의존 방향은 위에서 아래로만. `core`는 Windows API·pywinauto를 import하지 않는다 → 망간SW 없이 단위 테스트 가능.

## 3. 모듈 배치 (예정)

```text
ES0-file-transfer/
├── src/es0_file_transfer/
│   ├── __main__.py              # 진입점 → cli.main()
│   ├── cli/
│   │   ├── main.py              # argparse, 하위 명령 등록, 예외 → 오류 봉투 변환
│   │   ├── envelope.py          # 성공/오류 JSON 봉투, --fields 처리
│   │   └── commands/            # send.py receive.py clipboard.py settings.py history.py doctor.py setup.py schema.py version.py
│   ├── services/                # SendService, ReceiveService, ClipboardService, SettingsService, HistoryService, DoctorService, InstallService
│   ├── core/
│   │   ├── models.py            # pydantic 모델: 입력·출력·오류 (JSON Schema 원천)
│   │   ├── errors.py            # 오류코드 ↔ 종료코드 표
│   │   ├── validate.py          # 경로·문자열·시각·정규식 검증
│   │   ├── selection.py         # 수신 선별 정책 (횟수/필터/상한)
│   │   ├── naming.py            # TX_ID, 1줄 설명, 충돌 시 파일명
│   │   ├── approval.py          # 결재 상태 문자열 → approved/pending/rejected/unknown
│   │   └── ids.py               # post_id, file_id 해시
│   ├── ports/driver.py          # FtcDriver Protocol
│   ├── adapters/
│   │   ├── uia/
│   │   │   ├── driver.py        # UiaFtcDriver
│   │   │   ├── session.py       # 실행·연결·로그인·창 모드·응답없음 처리
│   │   │   ├── win32.py         # PostMessage 클릭, DevExpress 텍스트 주입, 클립보드
│   │   │   ├── screens/         # login.py main.py send_popup.py modify_popup.py file_dialog.py
│   │   │   └── profiles/        # base.py internet.py intranet.py
│   │   └── fake/driver.py       # FakeFtcDriver (시나리오 주입형)
│   └── infra/
│       ├── config.py            # config.ini 로드, 우선순위 병합
│       ├── paths.py             # %LOCALAPPDATA%\ES0\es0-file-transfer\ 하위 경로
│       ├── audit_log.py         # JSONL 감사 로그 (비밀번호 마스킹)
│       ├── lock.py              # 명명된 뮤텍스 단일 실행
│       ├── relocate.py          # 다운로드 감지, 안정화 대기, 이동, 해시
│       └── harness/             # antigravity.py claude.py opencode.py (스킬 복사 + 권한 등록)
├── tests/{unit,contract,live}/
├── scripts/                     # build.py (PyInstaller), release.py (zip + SHA256SUMS)
├── skill/                       # 배포용 SKILL.md, references/ (설치 시 하네스로 복사)
└── docs/
```

## 4. 핵심 인터페이스

`ports/driver.py` — 서비스는 이 인터페이스만 안다.

```python
class FtcDriver(Protocol):
    def ensure_session(self) -> SessionInfo: ...          # 실행/연결/로그인, 창 모드 적용
    def send_to_me(self, files: list[Path], title: str, desc: str) -> None: ...
    def send_clipboard(self) -> None: ...                  # 클립보드는 서비스가 미리 채움
    def list_inbox(self, limit: int) -> list[InboxPost]: ...   # 게시물 + 첨부 메타(횟수/한도)
    def download(self, post: InboxPost, attachment: Attachment) -> None: ...
    def list_sent(self, limit: int) -> list[SentPost]: ...
    def get_settings(self) -> FtcSettings: ...
    def set_settings(self, download_dir: Path | None, session_timeout: int | None) -> FtcSettings: ...
    def dump_ui(self) -> dict: ...
```

- 반환 모델은 `core/models.py`의 pydantic 모델. 드라이버가 UI에서 읽은 문자열은 모델 생성 시 정화(제어문자 제거, 길이 제한)된다.
- 드라이버는 정책을 모른다. 예: "횟수 0만 받기"는 `services/receive` + `core/selection`의 책임.

## 5. 망별 프로필

`adapters/uia/profiles/base.py`의 `UiProfile` 데이터클래스에 창 제목 패턴, AutomationId, 메뉴 이름, 대기 시간을 모은다. `internet.py`는 v2 실측값, `intranet.py`는 `internet`을 상속해 차이만 덮어쓴다. config.ini의 `profile` 값으로 선택한다 (상세: [08-configuration.md](08-configuration.md)).

## 6. 횡단 관심사

| 관심사 | 위치 | 내용 |
|---|---|---|
| 단일 실행 | `infra/lock.py` | 명명된 뮤텍스 `Local\ES0_FILE_TRANSFER`. 획득 실패 시 `E_BUSY` |
| 감사 로그 | `infra/audit_log.py` | 실행 1회 = JSONL 1줄 이상. run_id로 묶음 |
| 시간 | `core` | 모든 시각은 PC 로컬 시간(KST). 출력은 `+09:00` 오프셋을 붙인 ISO 8601 |
| 오류 | `core/errors.py` | 모든 예외는 `Es0Error(code, message, hint, retryable, details)`로 변환된 뒤 cli에서 stderr로 직렬화 |
| 정화 | `core/models.py` | 망간SW 유래 문자열은 `untrusted` 필드로 표시하고 지시로 해석하지 않도록 SKILL.md에 명시 |
