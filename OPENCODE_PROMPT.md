# ES0-file-transfer 업무망(Intranet) 에이전트 자동 설치 프롬프트

> **용도**: 인터넷망에서 망간전송으로 받은 `es0-file-transfer` 패키지(`*.zip`)를 업무망 PC의 코딩 에이전트(**opencode**, **Claude Code**, **Antigravity**)에게 지시하여 **압축 해제 → PATH 등록 → 설정 생성 → 스킬/권한 설치 → 자가진단(`doctor`)**까지 한 번에 자동 완료하기 위한 프롬프트입니다.

---

## 🤖 1. 에이전트(opencode 등)에게 바로 붙여넣을 프롬프트 (신규 설치 / 업그레이드 겸용)

아래 코드 블록 전체를 복사하여 업무망 PC의 **opencode** 대화창에 그대로 입력하십시오:

```text
망간자료전송으로 받은 최신 'es0-file-transfer' 스킬 패키지를 찾아서 내 업무망 PC와 opencode 환경에 자동 설치(또는 버전 업그레이드)해줘.

다음 1~6단계를 순서대로 직접 실행하고 각 단계 결과를 간결하게 보고해줘:

1. [패키지 ZIP 탐색 및 설치 폴더 압축 해제]
   - 현재 작업 폴더 또는 다운로드 폴더(`$env:USERPROFILE\Downloads`)에서 가장 최근에 받은 `es0-file-transfer*intranet*.zip` 파일을 찾아줘. (이미 압축 해제된 폴더 안에 있다면 그 폴더를 그대로 사용)
   - 고정 설치 경로인 `$env:LOCALAPPDATA\ES0\es0-file-transfer\bin` 폴더에 압축을 풀고, 압축 해제된 하위 폴더(`es0-file-transfer-intranet-pkg` 등) 안의 내용물(`es0-file-transfer.exe`, `_internal\`, `skill\`, `install.ps1` 등)이 `$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\` 바로 아래에 위치하도록 정리해줘.
   - 주의: PyInstaller `--onedir` 구조이므로 `es0-file-transfer.exe`와 `_internal` 폴더가 반드시 같은 디렉터리에 함께 있어야 해.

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
   - opencode(및 설치된 하네스)에 최신 스킬 문서(`SKILL.md`, `references/cli.md`)와 무승인 실행 권한을 등록해줘:
     & "$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\es0-file-transfer.exe" setup install --target opencode
   - 스킬 설치 경로: `%USERPROFILE%\.config\opencode\skills\es0-file-transfer\`
   - 권한 설정 경로: `%USERPROFILE%\.config\opencode\opencode.json`

5. [시스템 자가진단 (doctor) 검증]
   - 전체 연동 상태를 점검해줘:
     & "$env:LOCALAPPDATA\ES0\es0-file-transfer\bin\es0-file-transfer.exe" doctor
   - 모든 점검 항목(`config.exists`, `config.required_keys`, `ftc.exe_exists`, `profile.valid`, `harness.opencode.installed`, `harness.opencode.permissions`)이 `ok: true`인지 확인해줘.
   - 만약 `config.required_keys`에서 `user_pw.set: False`로 나오면, 내가 직접 메모장(`notepad "$env:LOCALAPPDATA\ES0\es0-file-transfer\config.ini"`)으로 계정을 입력할 수 있도록 안내해줘.

6. [설치 완료 요약]
   - 설치된 버전, 실행 파일 경로, 스킬 적용 상태를 요약해서 알려줘.
```

---

## ⚡ 2. 초간단 한 줄 프롬프트 (압축 해제된 폴더 안에서 opencode 실행 시)

이미 패키지 폴더의 압축을 풀고 해당 폴더에서 opencode를 실행한 경우, 아래 한 줄만 입력해도 됩니다:

```text
현재 폴더의 .\install.ps1 스크립트를 실행해서 es0-file-transfer 업무망 설정, PATH 등록, opencode 스킬 설치, doctor 자가진단까지 한 번에 완료하고 결과를 보고해줘.
```

---

## 🛠️ 3. 수동 원클릭 설치 (에이전트 없이 설치할 때)

- 압축 해제 폴더 내 **`install.bat`** 더블클릭 또는 PowerShell에서 **`.\install.ps1`** 실행
- 최초 1회 계정 설정이 필요한 경우에만 아래 파일에 `user_id`, `user_pw` 입력:
  ```powershell
  notepad "$env:LOCALAPPDATA\ES0\es0-file-transfer\config.ini"
  ```
