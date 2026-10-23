# ES0-file-transfer 업무망(Intranet) 에이전트 설치 및 자체 개발·디버깅 프롬프트

> **용도**: 인터넷망에서 망간전송으로 받은 `es0-file-transfer` 올인원 패키지(`*.zip`)를 업무망 PC의 **opencode** 에이전트에게 전달하여 **스킬 설치**뿐만 아니라 **업무망 환경에서 발생하는 오류를 원본 소스 코드에서 직접 디버깅·수정·테스트·재빌드**까지 수행하게 하는 프롬프트입니다.

---

## 🛠️ 1. [개발·디버깅용] 업무망 opencode에서 직접 소스 수정 및 패치할 때 던질 프롬프트

업무망에서 실행 중 오류가 발생했을 때 아래 프롬프트를 **opencode**에 붙여넣고 발생한 증상을 함께 알려주십시오:

```text
망간자료전송으로 받은 'es0-file-transfer' 패키지에는 실행 바이너리뿐만 아니라 전체 원본 소스 코드(`src/`, `tests/`, `docs/design/`, `scripts/`, `skill/`, `wheels/`)가 모두 들어 있어.
업무망 환경에서 실행 중 발생하는 문제를 네가 직접 소스 코드를 분석·수정하고 테스트 및 재적용해줘.

[패키지 내 개발 환경 구조]
- `AGENTS.md`, `docs/design/` : 아키텍처, 제어 흐름(05), CLI 계약(06) 문서 (수정 전 반드시 참고)
- `src/es0_file_transfer/adapters/uia/profiles/intranet.py` : 업무망 전용 UI 식별자(AutomationId, 창 제목, 메뉴명) 프로필
- `src/es0_file_transfer/adapters/uia/driver.py` : PyWinAuto UIA 제어 드라이버 (송신/수신/첨부파일/탭 전환)
- `src/es0_file_transfer/adapters/uia/win32.py` : Win32 메시지 클릭, DevExpress 텍스트 주입, 모달/완료 얼랏창 닫기 및 창 정리(`cleanup_ftc_windows`)
- `src/es0_file_transfer/adapters/uia/session.py` : 망간SW 프로세스 탐색, 기동, 로그인 처리
- `tests/` : 단위 테스트(`tests/unit/`) 및 계약 테스트(`tests/contract/`)
- `scripts/build.py` : PyInstaller `--onedir` 실행 파일(`es0-file-transfer.exe` + `_internal/`) 재빌드 스크립트
- `wheels/` : 인터넷이 없는 업무망에서 editable 설치(`pip install -e .`), `pytest`, `pyinstaller` 실행을 위한 오프라인 휠 모음

[작업 및 디버깅 절차]
1. [실제 업무망 망간SW UI 구조 덤프 및 원인 분석]
   - 화면 요소나 팝업 인식 문제라면 먼저 현재 띄워진 업무망 망간SW의 UI 트리를 덤프해서 확인해줘:
     .\es0-file-transfer.exe doctor --dump-ui ui_dump.json
   - 또는 `$env:PYTHONPATH="src"; python -m es0_file_transfer doctor --dump-ui ui_dump.json` 으로 소스 코드를 직접 실행해 확인해줘.

2. [오프라인 개발 환경(Editable) 및 즉시 실행]
   - 재빌드 전 소스 수정 사항을 즉시 테스트하려면 `$env:PYTHONPATH="src"; python -m es0_file_transfer <명령>` 형태로 실행하거나,
   - 동봉된 `wheels/` 폴더를 이용해 오프라인 editable 설치를 수행해줘:
     pip install --no-index --find-links=wheels --no-build-isolation -e .

3. [소스 코드 수정 및 단위 테스트 검증]
   - 원인 파악 후 `src/es0_file_transfer/` 하위 코드를 수정하고 단위 테스트를 실행해 회귀 오류가 없는지 확인해줘:
     $env:PYTHONPATH="src"; python -m pytest -m "not live"

4. [실행 바이너리 재빌드 또는 설치 경로 반영]
   - 수정이 완료되면 아래 두 가지 방법 중 하나로 내 업무망 PC의 `es0-file-transfer` 명령에 즉시 반영해줘:
     (방법 A - exe 재빌드): `python scripts/build.py`를 실행해 `dist/es0-file-transfer.exe`와 `dist/_internal/`을 새로 빌드한 뒤, PATH에 등록된 설치 폴더(`$env:LOCALAPPDATA\ES0\es0-file-transfer\bin` 등)에 덮어쓰기.
     (방법 B - Python 직접 연결): PyInstaller가 없거나 빠른 반영이 필요하면, PATH에 있는 `es0-file-transfer.cmd`가 `python -m es0_file_transfer %*` (PYTHONPATH는 현재 패키지의 `src` 경로)를 호출하도록 래퍼 스크립트 연결.
   - 마지막으로 `es0-file-transfer setup install --target opencode` 및 `es0-file-transfer doctor`를 실행해 스킬 문서와 연동 상태를 최신화해줘.
```

---

## 🚀 2. [최초 설치 / 버전 업그레이드용] 업무망 opencode 자동 설치 프롬프트

```text
망간자료전송으로 받은 최신 'es0-file-transfer' 스킬 패키지를 찾아서 내 업무망 PC와 opencode 환경에 소스 코드까지 포함해 자동 설치(또는 버전 업그레이드)해줘.

다음 1~6단계를 순서대로 직접 실행하고 각 단계 결과를 간결하게 보고해줘:

1. [패키지 ZIP 탐색 및 설치 폴더 압축 해제]
   - 현재 작업 폴더 또는 다운로드 폴더(`$env:USERPROFILE\Downloads`)에서 가장 최근에 받은 `es0-file-transfer*intranet*.zip` 파일을 찾아줘.
   - 고정 경로인 `$env:LOCALAPPDATA\ES0\es0-file-transfer\bin` 폴더에 압축을 풀고, 압축 해제된 폴더 안의 모든 파일(`es0-file-transfer.exe`, `_internal\`, `src\`, `tests\`, `docs\`, `scripts\`, `skill\`, `wheels\` 등)이 `$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\` 바로 아래에 위치하도록 정리해줘.

2. [사용자 PATH 환경변수 등록 및 버전 확인]
   - 설치 폴더(`$env:LOCALAPPDATA\ES0\es0-file-transfer\bin`)를 Windows 사용자(User) 환경변수 `Path`와 현재 셸의 `$env:Path`에 등록해줘.
   - 다음 명령을 실행해 설치된 버전을 확인해줘:
     & "$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\es0-file-transfer.exe" version

3. [업무망(intranet) 프로필 설정 생성]
   - 업무망 프로필로 설정 파일을 생성(또는 갱신)해줘:
     & "$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\es0-file-transfer.exe" setup config --profile intranet
   - 설정 파일 경로는 `%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini`이며, 기존 파일이 있으면 `user_id`와 `user_pw`는 안전하게 보존돼.
   - 보안 수칙: `config.ini`를 열람해서 비밀번호를 출력하거나 나에게 비밀번호를 묻지 마.

4. [opencode 스킬 및 실행 권한 자동 등록]
   - opencode에 최신 스킬 문서(`SKILL.md`, `references/cli.md`)와 무승인 실행 권한을 등록해줘:
     & "$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\es0-file-transfer.exe" setup install --target opencode

5. [시스템 자가진단 (doctor) 검증]
   - 전체 연동 상태를 점검해줘:
     & "$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\es0-file-transfer.exe" doctor

6. [설치 완료 요약]
   - 설치된 버전, 실행 파일 및 소스 코드 경로(`src/`, `tests/`, `scripts/`), 스킬 적용 상태를 요약해서 알려줘.
```
