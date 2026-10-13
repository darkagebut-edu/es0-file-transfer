# opencode용 ES0-file-transfer 스킬 설치 및 설정 프롬프트

> **지시 목적**: 업무망 PC 환경에서 `es0-file-transfer` 망간자료전송 스킬을 opencode에 설치 및 설정하고, 시스템 자가진단(doctor)까지 완료합니다.

---

## 🤖 opencode에게 전달할 지시문 (프롬프트 전문)

아래 내용을 복사하여 업무망 PC의 **opencode**에게 입력하십시오:

```text
현재 작업 디렉터리에 압축 해제된 'es0-file-transfer' 망간자료전송 스킬 패키지를 바탕으로, 내 opencode 환경에 스킬을 설치하고 설정을 완료해줘.

다음 순서대로 작업하고 각 단계 결과를 간결하게 보고해줘:

1. [환경 확인]
   현재 폴더의 `es0-file-transfer.exe`를 사용하여 버전을 확인해줘:
   .\es0-file-transfer.exe version

2. [업무망 설정 생성]
   업무망(intranet) 프로필로 설정을 생성해줘:
   .\es0-file-transfer.exe setup config --profile intranet
   - 생성 위치: %LOCALAPPDATA%\ES0\es0-file-transfer\config.ini
   - 기존 설정이 있다면 user_id/user_pw는 보존돼.

3. [계정 정보 확인 안내]
   config.ini 파일에 망간전송 로그인 아이디(user_id)와 비밀번호(user_pw)가 설정되어 있는지 점검해줘.
   (보안 주의: 비밀번호는 대화창에 절대 출력하거나 묻지 말고, 비어있다면 메모장 notepad로 직접 열어서 입력하라고 사용자에게 안내해줘.)

4. [opencode 스킬 및 권한 등록]
   opencode 하네스에 스킬을 설치하고 실행 권한을 등록해줘:
   .\es0-file-transfer.exe setup install --target opencode
   - 스킬 설치 대상: %USERPROFILE%\.config\opencode\skills\es0-file-transfer\
   - 권한 등록 대상: %USERPROFILE%\.config\opencode\opencode.json

5. [시스템 자가진단]
   전체 연동 상태가 정상인지 자가진단을 수행해줘:
   .\es0-file-transfer.exe doctor
   - 출력된 JSON의 checks 항목 중 config, ftc.exe_exists, profile, harness.opencode.installed 가 모두 ok인지 확인해줘.

6. [완료 보고 및 사용 예시]
   모든 단계가 완료되면 설치 결과와 함께 망간전송 사용 예시(send, receive, clipboard, history)를 안내해줘.
```

---

## 🛠️ 수동 설치 또는 문제 해결 참고사항

1. **Python 가상환경에서 실행을 선호하는 경우**:
   - 패키지에 동봉된 `wheels/` 폴더를 통해 외부 인터넷 없이 오프라인 설치가 가능합니다:
     ```powershell
     pip install --no-index --find-links=wheels dist/es0_file_transfer-0.1.0-py3-none-any.whl
     # 또는 패키지 소스 모드
     pip install --no-index --find-links=wheels -e .
     ```
2. **원클릭 배치 파일**:
   - `install.bat` 또는 `install.ps1`을 실행하면 위 1~5단계가 자동으로 순차 실행됩니다.
3. **타 하네스(Antigravity / Claude Code) 동시 설치**:
   - `.\es0-file-transfer.exe setup install --target all` 명령을 실행하면 현재 PC의 모든 에이전트 하네스에 동시 설치 및 권한이 부여됩니다.
