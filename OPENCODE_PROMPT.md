# ES0-file-transfer 업무망(Intranet) 통합 개발·설치 프롬프트 (opencode용)

> **용도**: 망간전송으로 받은 단일 개발용 패키지(`es0-file-transfer-*-dev-kit.zip`)를 업무망 PC의 **opencode** 에이전트에게 설치 및 디버깅시킬 때 사용하는 통합 프롬프트입니다.

---

## 🚀 1. [최초 1회] 개발 환경 및 스킬 원클릭 설치

압축을 푼 폴더(예: `D:\es0-file-transfer-dev`)에서 **`install.bat`을 더블클릭**하거나, **opencode**에게 아래 한 줄을 입력하십시오:

```text
내가 다운로드(또는 작업 폴더)에 받은 es0-file-transfer-*-dev-kit.zip 압축을 풀고, 그 안의 install.ps1을 실행해서 오프라인 가상환경(.venv), Editable(-e .) 소스 연동, intranet 설정, opencode 스킬 등록, 단위 테스트(pytest)까지 한 번에 완료해줘.
```

`install.bat` / `install.ps1`이 자동으로 수행하는 작업:
1. 업무망 PC에 설치된 Python 3.12를 찾아 `.venv` 가상환경 생성
2. `wheels/` 폴더의 오프라인 휠 32종(`editables`, `hatchling`, `pydantic`, `pywinauto`, `pywin32`, `pytest`, `ruff`, `mypy`, `pyinstaller` 등)을 네트워크 없이 일괄 설치
3. 원본 소스(`src/es0_file_transfer`)를 **Editable 모드(`pip install -e .`)**로 연결 — **이후 `src/` 안의 파이썬 코드를 수정하면 재빌드 없이 즉시 `es0-file-transfer` 명령에 반영됨**
4. 사용자 `PATH` 환경변수 최상단에 `.venv\Scripts` 등록 (기존 구버전 경로 자동 정리)
5. `es0-file-transfer setup config --profile intranet` 및 `es0-file-transfer setup install --target opencode` 실행
6. `pytest -m "not live"` (62개 테스트) 및 `es0-file-transfer doctor` 검증

---

## 🛠️ 2. [코드 수정·디버깅 시] 업무망 opencode에 던질 프롬프트

업무망에서 실행 중 오류나 수정할 사항이 생기면, 압축을 푼 개발 폴더에서 **opencode**를 열고 아래 프롬프트와 함께 증상을 알려주십시오:

```text
이 폴더는 es0-file-transfer 원본 소스 코드가 .venv에 Editable 모드(-e .)로 설치된 개발 환경이야.
src/es0_file_transfer/ 아래의 파이썬 코드를 수정하면 재빌드할 필요 없이 es0-file-transfer 명령에 즉시 반영돼.

[핵심 소스 위치]
- AGENTS.md, docs/design/ : 설계 및 CLI 계약 문서
- src/es0_file_transfer/adapters/uia/profiles/intranet.py : 업무망 전용 UI 식별자(AutomationId, 창 제목, 메뉴명)
- src/es0_file_transfer/adapters/uia/driver.py : PyWinAuto UIA 제어 드라이버 (송신/수신/첨부파일/탭 전환)
- src/es0_file_transfer/adapters/uia/win32.py : Win32 메시지 클릭, 텍스트 주입, 완료 얼랏창 닫기 및 창 최소화(cleanup_ftc_windows)
- src/es0_file_transfer/adapters/uia/session.py : 망간SW 프로세스 탐색, 기동, 로그인 처리

[디버깅 및 검증 명령]
1. 현재 띄워진 업무망 망간SW UI 구조 덤프 확인:
   .\.venv\Scripts\es0-file-transfer.exe doctor --dump-ui ui_dump.json
2. 코드 수정 후 오프라인 단위 테스트 및 린트 실행:
   .\.venv\Scripts\pytest.exe -m "not live"
   .\.venv\Scripts\ruff.exe check .
3. 스킬 문서(skill/SKILL.md)까지 수정한 경우 opencode에 재반영:
   .\.venv\Scripts\es0-file-transfer.exe setup install --target opencode

내가 겪은 다음 문제를 분석해서 src/ 코드를 직접 수정하고 테스트해줘:
```
