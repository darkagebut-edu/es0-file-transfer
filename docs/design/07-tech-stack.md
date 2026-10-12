# 07. 기술스택

## 1. 선정 결과 (D-04)

| 영역 | 선택 | 이유 |
|---|---|---|
| 언어 | Python 3.12 | v2 UI 제어 지식 재사용. pywinauto 생태계 |
| 의존성·가상환경 | uv (`pyproject.toml` + `uv.lock`) | 재현 가능한 잠금, 빠른 설치. Python 자체도 uv가 관리 |
| UI 자동화 | pywinauto (backend `uia`) | DevExpress WinForms 컨트롤을 UIA로 탐색 |
| Win32 API | pywin32 | `PostMessage`, `WM_SETTEXT`, 클립보드, 뮤텍스, `IsHungAppWindow` |
| 모델·스키마 | pydantic v2 | 입력·출력 검증과 JSON Schema 자동 생성 (P7) |
| CLI | 표준 `argparse` | 의존성 최소화. 출력은 직접 JSON 직렬화 |
| 설정 | 표준 `configparser` | config.ini 유지 (D-05) |
| 패키징 | PyInstaller onefile, 콘솔 서브시스템 | Python 없는 PC 실행 (NFR-1) |
| 테스트 | pytest, pytest-cov | 3계층 테스트 (D-13) |
| 린트·포맷 | ruff (lint + format) | 단일 도구 |
| 타입 | mypy (`--strict`, `core`·`services`·`cli` 대상) | 계약 위반 조기 발견 |
| 훅 | pre-commit | 커밋 전 ruff, mypy, 단위·계약 테스트 |

버전 고정: 개발 시작 시점의 최신 안정판을 `uv.lock`에 고정한다. 이 문서에는 버전 번호를 적지 않는다(lock 파일이 원천).

## 2. 검토 후 제외한 대안

| 대안 | 제외 이유 |
|---|---|
| C# .NET Framework 4.8 + FlaUI | exe가 작고 대상과 같은 .NET 계열이지만, 처음부터 다시 학습·구현해야 함 |
| .NET 8 self-contained | 60MB 이상, 같은 재학습 비용 |
| Nuitka | 빌드 시간·C 컴파일러 필요. 백신 오탐이 실제로 문제 될 때 재검토 (R3) |
| click / typer | 의존성 추가 대비 이점 적음. argparse로 충분 |

## 3. 개발 환경

| 항목 | 값 |
|---|---|
| OS | Windows 11 (인터넷망 개발 PC) |
| Python | uv가 설치·관리하는 3.12 (`uv python install 3.12`). 기존 miniconda와 분리 |
| 망간SW | 인터넷망 PC에 설치된 실물. 실측 테스트에 사용 |
| 에디터·에이전트 | Antigravity, Claude Code |

주요 명령 (M0에서 확정 후 AGENTS.md에 기록):

```powershell
uv sync                              # 의존성 설치
uv run pytest tests/unit tests/contract
uv run pytest tests/live -m live     # 실물 망간SW 필요, 수동
uv run ruff check . ; uv run ruff format --check .
uv run mypy src
uv run python scripts/build.py       # dist/es0-file-transfer.exe
uv run python scripts/release.py     # dist/es0-file-transfer-vX.Y.Z-win64.zip
```

## 4. 빌드·배포 산출물

| 산출물 | 생성 | 내용 |
|---|---|---|
| `dist/es0-file-transfer.exe` | `scripts/build.py` | PyInstaller onefile. 버전 메타데이터 포함 (`--copy-metadata es0-file-transfer`) |
| `dist/es0-file-transfer-vX.Y.Z-win64.zip` | `scripts/release.py` | exe, `skill/SKILL.md`, `skill/references/*`, `config.ini.template`, `LICENSE`, `README.md`, `SHA256SUMS.txt` |

- 버전은 `pyproject.toml`의 `project.version` 하나. 코드는 `importlib.metadata.version("es0-file-transfer")`로 읽는다.
- `version` 명령의 `commit`은 빌드 시 `git rev-parse --short HEAD` 값을 빌드 정보 파일로 넣어 제공한다(이 파일은 커밋하지 않음).
- `dist/`는 `.gitignore` 대상. exe는 git에 넣지 않는다.

## 5. 라이선스 호환성

| 구성요소 | 라이선스 | MIT 배포 가능 여부 |
|---|---|---|
| pywinauto | BSD-3-Clause | 가능 |
| pywin32 | PSF | 가능 |
| pydantic | MIT | 가능 |
| PyInstaller | GPL-2.0 + 부트로더 예외 | 생성한 exe는 자유 배포 가능 |

릴리스 zip에 서드파티 라이선스 고지(`THIRD_PARTY_NOTICES.txt`)를 포함한다 (M7).
