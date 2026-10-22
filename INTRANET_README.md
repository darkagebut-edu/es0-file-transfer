# ES0-file-transfer 업무망(Intranet) 배포 및 설치 패키지 안내

본 패키지는 인터넷망에서 업무망으로 망간 전송된 **ES0-file-transfer** 올인원 설치 번들입니다.
업무망 PC의 **opencode** (또는 Claude Code, Antigravity) 에이전트에 본 스킬을 설치하고 연동할 수 있도록 필요한 모든 바이너리, 소스, 오프라인 의존성 휠, 프롬프트가 포함되어 있습니다.

---

## 📦 패키지 구성품

- `es0-file-transfer.exe` 및 `_internal/` : Python 무설치 고속 실행 바이너리 (PyInstaller `--onedir`)
- `skill/` : 에이전트 스킬 명세서 (`SKILL.md`, `references/cli.md`)
- `OPENCODE_PROMPT.md` : **opencode에 직접 주입하여 자동 설치를 지시하는 프롬프트**
- `install.bat` / `install.ps1` : 더블 클릭으로 실행 가능한 원클릭 설치 스크립트
- `config.ini.template` : 업무망(intranet) 기본 설정 템플릿
- `wheels/` : 오프라인 Python 환경용 의존성 및 패키지 휠 모음 (`es0-file-transfer`, `pydantic`, `pywinauto`, `pywin32` 등)
- `src/` : 순수 Python 소스 코드
- `SHA256SUMS.txt` : 번들 파일 무결성 검증 해시

---

## 🚀 빠른 설치 방법

### 방법 A. opencode에게 프롬프트 주입 (가장 권장)
1. 업무망 PC에서 opencode를 실행합니다.
2. 동봉된 `OPENCODE_PROMPT.md` 파일 안의 내용을 복사하여 opencode 대화창에 입력합니다.
3. opencode가 자동으로 설정을 생성하고 스킬을 등록한 뒤 자가진단(doctor)까지 마칩니다.

### 방법 B. 원클릭 스크립트 실행
1. `install.bat` (또는 PowerShell에서 `install.ps1`)을 실행합니다.
2. `%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini`를 열어 망간전송 아이디(`user_id`)와 비밀번호(`user_pw`)를 입력합니다.

### 방법 C. 수동 CLI 실행
```powershell
# 1. 설정 생성 (업무망 프로필)
.\es0-file-transfer.exe setup config --profile intranet

# 2. opencode 스킬 설치 및 권한 등록
.\es0-file-transfer.exe setup install --target opencode

# 3. 설정 확인 (계정 정보 입력)
notepad "$env:LOCALAPPDATA\ES0\es0-file-transfer\config.ini"

# 4. 연동 자가진단
.\es0-file-transfer.exe doctor
```

---

## 💡 주요 명령어 사용법

- **파일 전송 (인터넷망으로 송신)**:
  ```powershell
  es0-file-transfer send "C:\문서\보고서.docx" --title "업무보고서 전송"
  ```
- **파일 수신 (인터넷망에서 온 파일 받기 — 기본 다운로드 폴더 유지)**:
  ```powershell
  es0-file-transfer receive
  # 특정 폴더로 이동이 필요한 경우에만 --dest 지정:
  es0-file-transfer receive --dest "D:\망간수신"
  ```
- **클립보드 텍스트 전송**:
  ```powershell
  es0-file-transfer clipboard --text "전송할 코드 또는 텍스트"
  ```
- **전송 이력 확인**:
  ```powershell
  es0-file-transfer history --limit 10
  ```
