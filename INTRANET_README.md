# ES0-file-transfer 업무망(Intranet) 통합 개발·설치 키트 안내

본 패키지는 업무망 PC(Python 3.12 설치 완료 환경)에서 **별도 빌드 과정 없이 원본 소스 코드를 직접 수정·디버깅하고 즉시 실행**할 수 있도록 하나로 통합된 개발용 파일셋(`es0-file-transfer-*-dev-kit.zip`)입니다.

---

## 📦 폴더 구조 (단일 패키지)

- `install.bat` / `install.ps1` : **원클릭 오프라인 개발환경(.venv + Editable 소스 연동 + 스킬 등록) 및 단독 바이너리 폴백 자동 설치기**
- `OPENCODE_PROMPT.md` : **업무망 opencode에 붙여넣어 설치 및 코드 수정을 지시하는 프롬프트**
- `dist/es0-file-transfer.exe` : **Python 무설치 환경에서도 즉시 동작하는 단독 실행 바이너리 (`_internal/` 런타임 포함)**
- `mock_data/` : **시연 및 테스트용 모의 데이터 3종 (`weather_20261012_1300.csv`, `daily_analysis_report.pdf`, `handover_summary_memo.txt`)**
- `src/es0_file_transfer/` : 전체 원본 Python 소스 코드 (**수정 즉시 `es0-file-transfer` 명령에 반영됨**)
- `tests/` : 단위 테스트 및 계약 테스트 (65종)
- `docs/` : 설계 문서 (`docs/design/`) 및 UI 실측 자료 (`docs/legacy/`)
- `skill/` : 에이전트 스킬 명세서 (`SKILL.md`, `references/cli.md`)
- `wheels/` : 완전 오프라인 설치용 Python 3.12 휠 모음 (32종: `editables`, `hatchling`, `pydantic`, `pywinauto`, `pywin32`, `pytest`, `ruff`, `mypy`, `pyinstaller` 등)
- `scripts/` : 필요 시 단독 실행 파일(`.exe`)을 빌드할 수 있는 스크립트 (`scripts/build.py`)

---

## 🚀 설치 방법 (딱 한 번만 실행)

1. 압축 파일을 원하는 개발 폴더(예: `D:\es0-file-transfer-dev`)에 압축 해제합니다.
2. 폴더 안의 **`install.bat`을 더블클릭**합니다 (또는 PowerShell에서 `.\install.ps1` 실행).
   - 자동으로 `.venv` 생성 → `wheels/` 오프라인 설치 → `src/` Editable(`-e .`) 연결 → 사용자 `PATH` 등록 → `intranet` 프로필 및 `opencode` 스킬 설치 → `pytest` 검증까지 완료됩니다.
3. 최초 설치인 경우 `%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini` 파일에 망간SW `user_id`와 `user_pw`가 입력되어 있는지 확인합니다.

---

## 🛠️ 코드 수정 및 개발 방법

- **재빌드 불필요 (Editable 모드)**:
  `install.bat`이 `.venv`에 Editable 모드(`pip install -e .`)로 소스를 연결해 두었으므로, **opencode**나 에디터로 `src/es0_file_transfer/` 하위 `.py` 파일을 수정하고 저장하면 **그 즉시 `es0-file-transfer` 실행에 반영**됩니다.
- **단위 테스트 실행**:
  ```powershell
  .\.venv\Scripts\pytest.exe -m "not live"
  ```
- **업무망 망간SW UI 덤프 (화면 요소 디버깅용)**:
  ```powershell
  .\.venv\Scripts\es0-file-transfer.exe doctor --dump-ui ui_dump.json
  ```
