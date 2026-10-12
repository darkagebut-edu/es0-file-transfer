# 08. 설정·프로필·설치 경로

## 1. 경로 규칙

| 용도 | 경로 |
|---|---|
| 앱 데이터 루트 | `%LOCALAPPDATA%\ES0\es0-file-transfer\` |
| config.ini | `<루트>\config.ini` (`--config` > `ES0_FT_CONFIG` > 기본 경로) |
| 감사 로그 | `<루트>\logs\YYYY-MM.jsonl` |
| 스킬 설치 (Antigravity) | `%USERPROFILE%\.gemini\config\skills\es0-file-transfer\` |
| 스킬 설치 (Claude Code) | `%USERPROFILE%\.claude\skills\es0-file-transfer\` |
| 스킬 설치 (opencode) | `%USERPROFILE%\.config\opencode\skills\es0-file-transfer\` (M6에서 실측 확인) |

config.ini를 하네스 스킬 폴더 밖에 두는 이유: v2에서 `install.bat`가 스킬 폴더를 통째로 덮어써 계정이 사라졌다. 설정과 설치물을 분리하면 구조적으로 재발하지 않는다. 하네스 3곳이 같은 config를 공유한다.

## 2. config.ini 스키마

```ini
[ftc]
program_path = C:\자료교환클라이언트\FTC_Client_Main.exe
profile = internet            ; internet | intranet
user_id =
user_pw =                     ; 평문. 이 파일은 git에 넣지 않는다

[behavior]
window_mode = minimized       ; minimized | offscreen | normal
keep_running = true           ; 작업 후 망간SW 유지
kill_hung_instance = true     ; 응답 없는 망간SW 자동 종료 후 재실행
login_timeout_sec = 30
ui_timeout_sec = 15
download_wait_sec = 60

[send]
title_prefix = 망간전송 자동화
verify = true

[receive]
max_items = 20
on_conflict = suffix          ; suffix | skip | overwrite

[clipboard]
max_chars = 100000
```

우선순위: CLI 인자 > 환경변수 `ES0_FT_<섹션>_<키>` (예: `ES0_FT_BEHAVIOR_WINDOW_MODE`) > config.ini > 코드 기본값.

검증: 알 수 없는 섹션·키는 `warnings`로 보고(실패 아님). 열거값 오류·숫자 범위 오류는 `E_CONFIG`.

`setup config --auto-detect` 탐색 순서: 레지스트리 `HKLM\Software\자료교환클라이언트\Install_Dir` → `C:\자료교환클라이언트` → `C:\Program Files\자료교환클라이언트` → `C:\Program Files (x86)\자료교환클라이언트` → `D:\자료교환클라이언트`.

## 3. 망별 프로필 (D-16)

코드 위치: `src/es0_file_transfer/adapters/uia/profiles/`.

```python
@dataclass(frozen=True)
class UiProfile:
    name: str
    login_title_re: str            # internet: r"인터넷망 로그인"
    main_title_re: str             # internet: r".+ 님의 인터넷망 자료전송"
    main_auto_id: str = "FrmFtcClientMain"
    login_auto_id: str = "FrmLogin"
    send_popup_auto_id: str = "FrmPackFilePop"
    modify_popup_auto_id: str = "FrmModify"
    ribbon_send_to_me: str = "내게 보내기"
    ribbon_clipboard: str = "클립보드 보내기"
    ribbon_modify: str = "정보 변경"
    nav_inbox: str = "받은 파일함"
    nav_sent: str = "보낸 파일함"
    target_network_checkbox: str = "chkNetwork_01"
    desc_required: bool = False    # intranet → internet 송신은 내용 필수
    # ... 컨트롤 AutoId, 그리드 컬럼명, 팝업 버튼 문구, 대기 시간
```

| 항목 | internet | intranet (초기 가정, M7 실측으로 확정) |
|---|---|---|
| 로그인 창 제목 | `인터넷망 로그인` | `업무망 로그인` |
| 메인 창 제목 | `… 님의 인터넷망 자료전송` | `… 님의 업무망 자료전송` |
| 송신 대상 망 체크박스 | `업무망` | `인터넷망` |
| 내용 필수 | 아니오 | 예 |
| 나머지 AutoId | v2 실측값 | internet과 같다고 가정 |

규칙:
- `intranet`은 `internet`을 복사한 뒤 다른 값만 덮어쓴다(`dataclasses.replace`).
- 프로필 차이를 발견하면 `doctor --dump-ui` 결과와 함께 `docs/legacy/ui-diff-intranet.md`에 기록하고 프로필을 고친다.
- 프로필 값은 테스트로 고정한다: 프로필별 스냅샷 테스트가 의도하지 않은 변경을 잡는다.

## 4. 하네스 권한 등록 (F7)

| 하네스 | 설정 파일 | 등록 내용 | 확정 상태 |
|---|---|---|---|
| Antigravity | `%USERPROFILE%\.gemini\config\config.json` → `userSettings.globalPermissionGrants.allow` | `command(<exe 절대경로>)` 접두사 규칙. 와일드카드 금지 | v2 실측 |
| Claude Code | `%USERPROFILE%\.claude\settings.json` → `permissions.allow` | `Bash(<exe 경로>:*)`, `PowerShell(<exe 경로>:*)` 형식 | M6에서 최신 문서·실측으로 확정 (R7) |
| opencode | `%USERPROFILE%\.config\opencode\opencode.json` → `permission.bash` | `"<exe 경로> *": "allow"` 형식 | M6에서 업무망 실측으로 확정 (R7) |

공통:
- 수정 전 원본을 `*.es0bak-YYYYMMDDHHMMSS`로 백업.
- JSON을 파싱해 병합. 문자열 치환 금지. 기존 항목 순서 유지, 중복 추가 금지(멱등).
- 파싱 실패(주석 포함 JSONC 등) 시 수정하지 않고 `E_CONFIG` + 수동 등록 방법을 hint로 반환.
- 등록 범위는 래퍼 exe 1개로 한정. `Get-Process` 같은 범용 명령은 등록하지 않는다(최소 권한).

## 5. git 제외 대상

`.gitignore`에 포함: `config.ini`, `*.es0bak-*`, `dist/`, `build/`, `*.spec`, `.venv/`, `__pycache__/`, `*.log`, `logs/`, `*.jsonl`, `_build_info.py`.
