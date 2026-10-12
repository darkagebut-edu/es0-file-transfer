# FTC 망간자료전송(i-oneNet) 자동화 기술 레퍼런스 가이드

## 1. 개요 및 UI 프레임워크 아키텍처

휴네시온 i-oneNet 망간자료전송 클라이언트(`FTC_Client_Main.exe`)는 **.NET Windows Forms** 기반에 **DevExpress v14.2 WinForms** UI 프레임워크가 결합되어 있습니다.  
Win32 표준 메시지(`WM_COMMAND`, `WM_LBUTTONDOWN/UP`)와 Microsoft UI Automation(UIA)을 복합 활용하여 100% 무인 자동화를 구현합니다.

---

## 2. 핵심 윈도우 및 컨트롤 맵 (UI Automation Map)

### 가. 로그인 창 (`FrmLogin`)
- **ID 입력란**: `idTextEdit` (DevExpress TextEdit 내부 `EDIT` 컨트롤)
- **PW 입력란**: `passTextEdit` (DevExpress PasswordTextEdit 내부 `EDIT` 컨트롤)
- **로그인 버튼**: `loginLabelControl` (클릭 시 `FrmFtcClientMain`으로 전이)

### 나. 메인 화면 (`FrmFtcClientMain`)
- **상단 리본**: `ribbonControl`
  - `내게 보내기` 버튼: 자료 전송 팝업(`FrmPackFilePop`) 호출
  - `정보 변경` 버튼: 환경설정 팝업(`FrmModify`) 호출
- **좌측 네비게이션**: `nbcLeftMenu` (DevExpress NavBarControl)
  - `받은 파일함` 메뉴 항목
  - `보낸 파일함`, `휴지통`
- **상단 도구 모음**: `btnRefresh` (최신 내역 갱신)
- **수신 목록 그리드**: `packListGridControl` (DevExpress XtraGrid)
- **하단 상세 영역**: `UcPackFileInfo`
  - 게시물 제목: `labelTitle`
  - 첨부파일 그리드: `gridAttachFileList` (`파일명`, `다운로드 횟수`, `다운로드` 버튼 열)
  - 일괄 다운로드 버튼: `btnAllDownload`

### 다. 정보 변경 창 (`FrmModify`) - 다운로드 경로 실시간 확인
- **탭 컨트롤**: `tabCtrlModify`
  - `세션 시간 변경`
  - `다운로드 경로 변경` (`tabDownloadPath`)
  - `비밀번호 변경` (`tabChangePassword`)
  - `클립보드`
- **다운로드 경로 입력란**: `file_download_path` (현재 설정된 실제 다운로드 경로가 저장된 `Edit` 컨트롤)
- **폴더 찾기 버튼**: `btnSelectFolder`
- **닫기 버튼**: `cancel` (조회 후 설정을 변경하지 않고 즉시 닫기 위해 사용)

### 라. 자료 전송 팝업 (`FrmPackFilePop`)
- **전송 제목**: `txtTitle`
- **파일 추가 버튼**: `btnFileOpenDialog` (표준 Windows OpenFileDialog `#32770` 호출)
- **첨부파일 목록**: `gridAttachFile` (DevExpress XtraGrid)
- **전송 버튼**: `btnSend`
- **승인 대화상자**: 결재/보안 정책에 따른 확인 팝업 자동 승인 처리

---

## 3. 핵심 자동화 제어 기술 메커니즘

### 1) ScreenToClient 기반 비동기 마우스 정밀 클릭
DevExpress XtraGrid의 행이나 버튼 셀은 모달 대화상자를 트리거하는 경우가 많습니다. 동기식 `click()` 호출 시 파이썬 프로세스가 블로킹될 수 있으므로, UIA 사각형의 중심 좌표를 부모 HWND 기준의 Client 좌표로 변환하여 `WM_LBUTTONDOWN` / `WM_LBUTTONUP` 메시지를 `PostMessage`로 전달합니다:

```python
def click_uia_screentoclient(target_hwnd, uia_elem):
    rect = uia_elem.rectangle()
    cx = (rect.left + rect.right) // 2
    cy = (rect.top + rect.bottom) // 2
    c_pt = win32gui.ScreenToClient(target_hwnd, (cx, cy))
    lparam = ((c_pt[1] & 0xFFFF) << 16) | (c_pt[0] & 0xFFFF)
    win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
    time.sleep(0.02)
    win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONUP, 0, lparam)
```

### 2) Y 좌표 정렬을 통한 XtraGrid 고정 순회
DevExpress GridControl은 행을 선택할 때 UIA 트리 내의 자식 요소 순서(인덱스)가 동적으로 변경될 수 있습니다. 따라서 화면상의 절대 Y 좌표(`top`)를 기준으로 정렬하여 1행부터 N행까지 순차적으로 누락 없이 검사합니다:

```python
raw_rows = [
    c
    for c in grid.descendants()
    if c.element_info.control_type == "Custom" and "Row" in (c.element_info.name or "")
]
current_rows = sorted(raw_rows, key=lambda x: x.rectangle().top)
```

### 3) TextEdit 컨트롤 모델 동기화
DevExpress TextEdit 내부의 네이티브 `EDIT` 핸들에 `WM_SETTEXT`로 텍스트를 주입한 후, 부모 컨트롤에 `EN_CHANGE` 및 `EN_UPDATE` 알림을 전송하여 DevExpress 데이터 바인딩 모델을 즉시 갱신합니다.

### 4) OpenFileDialog 파일 경로 일괄 주입 및 첨부 검증
1. `btnFileOpenDialog` 클릭 ➡️ Windows 표준 파일 열기 대화상자(`#32770`) 감지
2. 파일명 입력란(CtrlID `1148` 또는 `Edit`)에 큰따옴표로 묶인 파일 경로 목록 주입
3. 열기 버튼(ID `1`) 클릭 ➡️ `gridAttachFile`의 행(Row) 생성 여부를 확인하여 첨부 무결성 검증

---

## 4. 완전 동적 송수신 아키텍처 및 서브에이전트 연동

```
┌────────────────────────────────────────────────────────────────────────┐
│                        AI Agent Integration Layer                      │
│             (Antigravity, Hermes, Claude Code, Cursor, etc.)           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                  ┌─────────────────┴─────────────────┐
                  ▼                                   ▼
        [ 동적 송신 (Send) ]               [ 동적 수신 (Receive) ]
  - 파일/폴더/와일드카드 인자 전달        - 망간SW '정보 변경'에서 다운로드 경로 조회
  - 원본 보존 & 내게 보내기 전송         - 받은파일함 내 '0회 다운로드' 파일 선별
                                         - 기본: 망간SW 다운로드 폴더 유지
                                         - 맞춤: FileRelocatorSubagent 실행
                                                 (지정 목적지 폴더로 즉시 이동)
```

### 1) 동적 송신 엔진 (`ftc_transfer_automation.py`)
- 고정된 송신 폴더 규칙을 제거하고, 명령행 인자로 전달된 단일 파일, 다중 파일, 디렉터리(하위 파일 일괄 탐색), 와일드카드(`*.xlsx`)를 수집하여 즉시 전송합니다.

### 2) 다운로드 경로 실시간 확인 (`ftc_receive_automation.py`)
- 사용자마다 망간SW 설정이 다를 수 있으므로, 수신 시작 시 `FrmModify > tabDownloadPath`를 열어 `file_download_path` 값을 읽어온 후 창을 닫습니다. (설정값은 일체 변경하지 않음)

### 3) 파일 이동 전담 서브에이전트 (`file_relocator.py`)
- 사용자 또는 AI 에이전트가 특정 저장 목적지(예: `D:\프로젝트\data`)를 지정한 경우, 다운로드가 감지되는 즉시 **`FileRelocatorSubagent`**가 동작하여 파일을 목적지 폴더로 안전하게 이동시킵니다.
- 대상 위치에 동일 이름 파일이 존재할 경우 `파일명_YYYYMMDD_HHMMSS.확장자`로 타임스탬프를 부여하여 덮어쓰기 유실을 방지합니다.
