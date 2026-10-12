# 📊 [명세서] 망간전송SW(FTC / i-oneNet) UI 전수 분석 및 pywinauto CLI 제어 명세

본 문서는 에이전트가 화면(GUI)을 직접 시각적으로 해석하지 않고도 망간전송SW(`FTC_Client_Main.exe`)를 100% CLI 기반으로 완벽 통제할 수 있도록 작성된 종합 기술 명세서입니다.

---

## 1. 망간전송SW UI 화면 캡처 및 구성 분석

실제 구동 환경에서 `FTC_Client_Main.exe`를 구동 및 제어하여 8개 핵심 UI 화면의 고해상도 캡처와 UIA 컨트롤 덤프(Control Dump)를 생성 완료하였습니다.

### 🖼️ 획득된 화면 캡처 및 덤프 파일 현황
1. **로그인 화면**: [screen_login.png](screens/screen_login.png) (72.4 KB)
2. **메인 화면 (초기 상태)**: [screen_main.png](screens/screen_main.png) (71.2 KB)
3. **메인 화면 (게시물 상세 선택 상태)**: [screen_main_detail.png](screens/screen_main_detail.png) (108.4 KB, 430개 컨트롤)
4. **자료 전송 팝업 (파일 보내기)**: [screen_send_pop.png](screens/screen_send_pop.png) (37.2 KB, 125개 컨트롤)
5. **정보 변경 팝업 - 세션 시간 변경**: [screen_modify_세션_시간_변경.png](screens/screen_modify_세션_시간_변경.png) (19.5 KB)
6. **정보 변경 팝업 - 다운로드 경로 변경**: [screen_modify_다운로드_경로_변경.png](screens/screen_modify_다운로드_경로_변경.png) (16.6 KB)
7. **정보 변경 팝업 - 비밀번호 변경**: [screen_modify_비밀번호_변경.png](screens/screen_modify_비밀번호_변경.png) (16.7 KB)
8. **정보 변경 팝업 - 클립보드**: [screen_modify_클립보드.png](screens/screen_modify_클립보드.png) (16.7 KB, 51개 컨트롤)
9. **컨트롤 트리 덤프 파일**:
   - [main_detail_dump.txt](dumps/main_detail_dump.txt) (메인 상세 430개 노드)
   - [send_pop_dump.txt](dumps/send_pop_dump.txt) (전송 팝업 125개 노드)
   - [modify_pop_dump.txt](dumps/modify_pop_dump.txt) (정보 변경 51개 노드)

---

## 2. 각 화면별 표출 기능 및 컨트롤 전수 목록

### 가. 화면 A: 로그인 화면 (`FrmLogin`)
- **윈도우 식별자**: Title = `"인터넷망 로그인"`, AutoID = `"FrmLogin"`, Class = `WindowsForms10.Window.8.app.0.bf7771_r8_ad1`
- **표출 기능 및 버튼 목록**:
  1. **아이디 입력창**: `AutoID='idTextEdit'` (DevExpress TextEdit 내부 `EDIT` 컨트롤)
  2. **비밀번호 입력창**: `AutoID='passTextEdit'` (DevExpress PasswordTextEdit 내부 `EDIT` 컨트롤)
  3. **아이디 저장 체크박스**: `AutoID='chkIdSave'` (Name = `"아이디 저장"`, CheckBox)
  4. **로그인 실행 버튼**: `AutoID='loginLabelControl'` (전원 아이콘 + "로그인" LabelControl/Button)
  5. **시스템 창 제어**: 최소화, 최대화, 닫기 버튼

### 나. 화면 B: 메인 화면 (`FrmFtcClientMain`)
- **윈도우 식별자**: Title = `"{사용자명} 님의 인터넷망 자료전송"`, AutoID = `"FrmFtcClientMain"`, Class = `WindowsForms10.Window.8.app.0.bf7771_r8_ad1`
- **영역 B-1: 상단 리본 메뉴 (`AutoID='ribbonControl'`)**:
  1. **파일 그룹**:
     - `내게 보내기` (Button): 본인 계정 대상 전송 팝업(`FrmPackFilePop`) 호출
     - `새로 보내기` (Button): 타 수신자 지정 전송 팝업 호출
     - `파일...` (SplitButton): 파일 드롭다운 메뉴
  2. **클립보드 그룹**:
     - `클립보드 보내기` (Button): 원클릭 클립보드 텍스트/이미지 전송
     - `클립보드...` (SplitButton)
  3. **URL 그룹**: `URL 보내기` (Button)
  4. **인증서 그룹**: `인증서 가져오기`, `인증서 갱신`
  5. **PC URL 그룹**: `URL 신청`, `허용 URL 확인`
  6. **승인 권한 그룹**: `위임`, `위임 현황`
  7. **사후승인 그룹**: `사후승인 설정`
  8. **환경설정 그룹**:
     - `사용자 이력` (Button): 계정 접속/작업 이력
     - `개인정보 탐지 이력` (Button): 전송 파일 내 개인정보 검출 이력
     - `정보 변경` (Button): 환경설정 팝업(`FrmModify`) 호출
     - `정보` (Button): 버전 및 프로그램 라이선스 정보
     - `파일 송수신 이력` (Button): 파일 단위 송수신 로그
     - `결재 이력` (Button): 결재 승인/반려 이력
  9. **다운로드 그룹**:
     - `다운로드 폴더 열기` (Button): 윈도우 탐색기로 현재 다운로드 폴더 즉시 오픈
  10. **공지/매뉴얼/종료 그룹**:
      - `공지사항`, `사용자 매뉴얼 다운로드`, `로그아웃`, `종료` (Button)

- **영역 B-2: 좌측 네비게이션 바 (`AutoID='nbcLeftMenu'`)**:
  - 그룹: `파일 송수신`
    1. `받은 파일함` (Hyperlink): 수신된 게시물 목록 조회 (미수신/수신완료 뱃지 카운트 표출)
    2. `보낸 파일함` (Hyperlink): 내가 전송한 파일 목록 조회
    3. `휴지통` (Hyperlink): 삭제된 게시물 목록 조회 및 복원

- **영역 B-3: 검색 및 필터 툴바**:
  1. `dteFrom`, `dteTo` (DateEdit): 보낸 날짜 시작/종료 범위 필터
  2. `cboApprovalState` (ComboBox): 결재 상태 필터 (전체, 결재 대기, 진행 중, 결재 완료, 반려, 회수, 결재 예외, 관리자 승인, 관리자 반려)
  3. `textEdit2` (TextEdit): 보낸 사람 검색어
  4. `textEdit3` (TextEdit): 제목 검색어
  5. `txtFileName` (TextEdit): 파일명 검색어
  6. `cboIsRead` (ComboBox): 읽음 여부 (전체, 읽음, 안 읽음)
  7. `btnSearch` (Button): 조건 검색 실행 버튼 (돋보기 아이콘)
  8. `cbListRatio` (ComboBox): 목록 분할 화면 비율 (30%, 50%, 70%)
  9. `btnSelectAll` (Button): 목록 전체 삭제
  10. `btnDelete` (Button): 선택 삭제
  11. `btnRefresh` (Button): 최신 데이터 갱신 (리프레시)

- **영역 B-4: 수신/송신 목록 그리드 (`AutoID='packListGridControl'`)**:
  - DevExpress XtraGrid 컬럼: `선택`(Checkbox), `상태`(봉투 아이콘), `보낸 사람`, `제목`, `결재 상태`, `보낸 날짜`, `파일 개수`

- **영역 B-5: 하단 상세 정보 영역 (`AutoID='UcPackFileInfo'`)**:
  1. `labelTitle` (Text): 게시물 전체 제목
  2. `btnDel` (Button): 해당 게시물 단건 삭제
  3. `tabNetwork` (Tab): 송수신 방향 탭 (`업무망 > 인터넷망`)
  4. `labelSendDate`, `labelSendName`, `labelReceiveName` (Text): 송수신자 및 일시 메타정보
  5. `ucApprovalView1`, `ucApprovalView2` (Approval Panel): 기안자 및 결재선 상태 표시
  6. `labelContents` (Text): 게시물 본문 설명
  7. `labelAttatchFile` (Text): 첨부파일 개수 및 유효기간 안내
  8. `btnSelectedDownload` (Button): 선택 파일 받기
  9. `btnAllDownload` (Button): 전체 파일 일괄 받기
  10. `gridAttachFileList` (DevExpress XtraGrid):
      - 컬럼: `선택`, `파일명`, `파일 크기`, `다운로드 제한 횟수`, `다운로드 횟수` (핵심 파싱 대상), `다운로드` (개별 버튼 셀), `압축파일내용`
  11. `lblApprovalListTitle` / `gridApprovalList`: 결재 이력 목록
  12. `lblFileHistoryListTitle` / `gridFileHistoryList`: 파일 송수신 상세 감사 로그

### 다. 화면 C: 자료 전송 팝업 ("파일 보내기" `FrmPackFilePop`)
- **윈도우 식별자**: Title = `"파일 보내기"`, AutoID = `"FrmPackFilePop"`, Class = `WindowsForms10.Window.8.app.0.bf7771_r8_ad1`
- **표출 기능 및 버튼 목록**:
  1. **전송 대상 단말**:
     - `btnPolicy` (Button): "정책 확인"
     - `chkNetwork_01` (CheckBox): "업무망" 선택 체크박스
  2. **제목 및 내용 입력**:
     - `txtTitle` (TextEdit): 전송 제목 입력란
     - `txtText` (MemoEdit): 전송 사유 및 상세 내용 입력란 (업무망 to 인터넷망 전송 시 필수 입력)
  3. **첨부파일 조작**:
     - `btnFolderOpenDialog` (Button): "폴더 추가" (폴더 선택 대화상자)
     - `btnFileOpenDialog` (Button): "파일 추가" (Win32 `#32770` 파일 열기 대화상자 호출)
     - `btnFileAllDelete` (Button): "전체 삭제"
     - `btnFileSeletedDelete` (Button): "선택 삭제"
     - `gridAttachFile` (XtraGrid): 첨부파일 목록 (파일명, 크기, 폴더, 수정한 날짜, 진행 상태)
     - `pbcUploading` (ProgressBar): 업로드 진행률 게이지
  4. **결재선 및 정책 옵션**:
     - `dateEdit` (DateEdit): 파일 유효기간 (기본값: 전송일 기준 +5~7일)
     - `cbDownloadLimit` (ComboBox): 다운로드 제한 횟수 (1회, 2회, 3회)
     - `txtException` (Text): "*결재예외 망" 정책 알림
  5. **실행 제어**:
     - `btnSend` (Button): "보내기" (전송 개시)
     - `btnCancel` (Button): "취소" (전송 취소 및 창 닫기)

### 라. 화면 D: 정보 변경 팝업 (`FrmModify`)
- **윈도우 식별자**: Title = `"정보 변경"`, AutoID = `"FrmModify"`, Class = `WindowsForms10.Window.8.app.0.bf7771_r8_ad1`
- **탭 컨테이너 (`AutoID='tabCtrlModify'`) 및 4대 탭 기능**:
  1. **탭 1: 세션 시간 변경 (`tabSessionTime`)**:
     - `txtSessionTimeout` (Edit): 세션 유지시간(분) (최대 999분)
  2. **탭 2: 다운로드 경로 변경 (`tabDownloadPath`)**:
     - `file_download_path` (Edit): 현재 망간SW에 설정된 수신 다운로드 절대 경로
     - `btnSelectFolder` (Button): "폴더 찾기" (Win32 폴더 브라우저 대화상자)
  3. **탭 3: 비밀번호 변경 (`tabChangePassword`)**:
     - `oldpw` (PasswordTextEdit): 현재 비밀번호
     - `newpw` (PasswordTextEdit): 새 비밀번호 (9~14자, 영문/숫자/특수문자)
     - `newpwre` (PasswordTextEdit): 새 비밀번호 확인
  4. **탭 4: 클립보드 (`tabClipboard`)**:
     - `rdoNet_01` (RadioButton): "업무망 (업무 PC)"
     - 단축키 조합 ComboBox 3종: `Alt` + `선택` + `F3`
  5. **공통 버튼**:
     - `save` (Button): "수정" (설정 서버 반영 및 저장)
     - `cancel` (Button): "닫기" (설정 변경 없이 창 닫기)

---

## 3. 망간SW 계층형 기능 구조표 (1Depth / 2Depth / 3Depth)

웹사이트 IA(Information Architecture) 방식으로 전 계층 기능 트리를 체계화하였습니다.

| 1 Depth (대분류) | 2 Depth (중분류) | 3 Depth (소분류/상세 액션) | 제어 컨트롤 (ID/Name) | 트리거 화면/위치 |
| :--- | :--- | :--- | :--- | :--- |
| **1. 인증 및 세션** | 1.1 사용자 로그인 | 아이디/패스워드 입력 및 전송 | `idTextEdit`, `passTextEdit`, `loginLabelControl` | `FrmLogin` |
| | | 아이디 저장 기억 토글 | `chkIdSave` | `FrmLogin` |
| | 1.2 세션 종료 | 계정 로그아웃 | `로그아웃` (Button) | `FrmFtcClientMain > ribbonControl` |
| | | 클라이언트 프로그램 완전 종료 | `종료` (`btnExit`), `WM_CLOSE` | `FrmFtcClientMain > ribbonControl` |
| **2. 파일 송신** | 2.1 내게 보내기 | 팝업 호출 (자기 자신 전송) | `내게 보내기` (Button) | `FrmFtcClientMain > ribbonControl` |
| | | 전송 제목 및 내용 작성 (분초ID + 1줄 설명) | `txtTitle`, `txtText` | `FrmPackFilePop` |
| | | 단일/다중 파일 경로 첨부 | `btnFileOpenDialog` ➡️ Win32 OpenFileDialog (ID 1148) | `FrmPackFilePop` |
| | | 폴더 단위 파일 일괄 첨부 | `btnFolderOpenDialog` ➡️ Win32 FolderBrowserDialog | `FrmPackFilePop` |
| | | 첨부 파일 목록 검증/삭제 | `gridAttachFile`, `btnFileSeletedDelete`, `btnFileAllDelete` | `FrmPackFilePop` |
| | | 유효기간 및 다운로드 횟수 제한 설정 | `dateEdit`, `cbDownloadLimit` | `FrmPackFilePop` |
| | | 전송 요청 실행 (단순 확인 팝업 자동 승인) | `btnSend` ➡️ 승인 대화상자 확인 | `FrmPackFilePop` ➡️ `#32770` |
| | 2.2 새로 보내기 | 타 수신자 지정 파일 전송 | `새로 보내기` (Button) | `FrmFtcClientMain > ribbonControl` |
| **3. 파일 수신** | 3.1 받은 파일함 탐색 | 수신함 이동 및 최신 내역 갱신 | `nbcLeftMenu > 받은 파일함`, `btnRefresh` | `FrmFtcClientMain` |
| | | 보낸 날짜 기간 필터링 | `dteFrom`, `dteTo` | `FrmFtcClientMain` |
| | | 결재 상태 / 읽음 여부 조건 검색 | `cboApprovalState`, `cboIsRead`, `btnSearch` | `FrmFtcClientMain` |
| | 3.2 게시물 및 첨부 분석 | 특정 게시물 행 선택 및 상세 로드 | `packListGridControl > Row N` | `FrmFtcClientMain` |
| | | 첨부파일 및 다운로드 횟수 식별 | `gridAttachFileList > Row N > 다운로드 횟수` | `UcPackFileInfo` |
| | 3.3 다운로드 실행 | 미수신(0회) 단건 파일 다운로드 | `gridAttachFileList > Row N > 다운로드` (Button) | `UcPackFileInfo` |
| | | 전체 파일 일괄 다운로드 | `btnAllDownload` | `UcPackFileInfo` |
| | | 선택 파일 일괄 다운로드 | `btnSelectedDownload` | `UcPackFileInfo` |
| | | 다운로드 완료 팝업 자동 승인 | `handle_download_popups` (`#32770 > 확인/닫기`) | Win32 Modal Dialog |
| | 3.4 수신 파일 동적 재배치 | 다운로드 폴더 ➡️ 목적지 폴더 이동 | `FileRelocatorSubagent` (자동 감지 및 타임스탬프 이동) | Background Agent |
| **4. 보낸파일 및 이력** | 4.1 보낸 내역 관리 | 보낸 파일 목록 조회 | `nbcLeftMenu > 보낸 파일함` | `FrmFtcClientMain` |
| | | 발송 결과/성공여부 검증 (TX_ID 매칭) | `packListGridControl > Row > 제목, 결재 상태` | `FrmFtcClientMain` |
| | | 전송 내역 선택 삭제 / 전체 삭제 | `btnDelete`, `btnSelectAll` | `FrmFtcClientMain` |
| | 4.2 휴지통 | 삭제된 게시물 복원 / 영구 삭제 | `nbcLeftMenu > 휴지통` | `FrmFtcClientMain` |
| | 4.3 송수신 감사 이력 | 송수신 일시, 크기, 송수신 IP 확인 | `gridFileHistoryList`, `파일 송수신 이력` | `UcPackFileInfo`, `FrmFileHistory` |
| | | 결재 승인선 이력 조회 | `gridApprovalList`, `결재 이력` | `UcPackFileInfo`, `FrmApprovalHistory` |
| **5. 환경설정** | 5.1 다운로드 경로 | 현재 기본 다운로드 위치 확인/조회 | `FrmModify > tabDownloadPath > file_download_path` | `FrmModify` |
| | | 다운로드 저장 폴더 변경 | `btnSelectFolder`, `save` | `FrmModify` |
| | 5.2 세션 시간 | 세션 유지시간 확인 및 연장 (최대 999분) | `FrmModify > tabSessionTime > txtSessionTimeout` | `FrmModify` |
| | 5.3 계정 보안 | 비밀번호 변경 | `FrmModify > tabChangePassword > oldpw, newpw, newpwre` | `FrmModify` |
| | 5.4 클립보드 전송 | 전송망 지정 및 전송 단축키 설정 | `FrmModify > tabClipboard > rdoNet_01, cbKey` | `FrmModify` |
| **6. 부가 기능** | 6.1 클립보드 송신 | 현재 클립보드 내용 망간 즉시 전송 | `클립보드 보내기` | `FrmFtcClientMain > ribbonControl` |
| | 6.2 폴더 열기 | 현재 다운로드 저장 폴더 탐색기 실행 | `다운로드 폴더 열기` | `FrmFtcClientMain > ribbonControl` |
| | 6.3 도움말/공지 | 최신 시스템 공지 및 매뉴얼 확인 | `공지사항`, `사용자 매뉴얼 다운로드` | `FrmFtcClientMain > ribbonControl` |

---

## 4. 망간SW 사용자 입력 및 저장 상태정보 전수 분석

망간SW가 사용자의 입력을 받아 영구(Persistent) 또는 세션(In-Memory/Server-Sync) 단위로 저장하는 모든 상태정보를 저장소 위치별로 분류하였습니다.

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        망간SW 상태정보 저장 아키텍처 분류                               │
├────────────────────────────────┬───────────────────────────────┬───────────────────────┤
│    로컬 파일 시스템 (INI)       │    윈도우 레지스트리 (Registry) │  서버 동기화 (Server DB/UI)   │
├────────────────────────────────┼───────────────────────────────┼───────────────────────┤
│ • SAVE_ID (로그인 계정 ID)     │ • Install_Dir (설치 경로)      │ • file_download_path (다운위치)│
│ • MAINLAYOUT_LIST_RATE (분할비) │ • ToolBar BHO 레지스트리 등록   │ • SessionTimeout (세션 유지분)│
│ • NETWORK_NAME (망 접속 모드)   │ • BrowserSendFileSaveClient   │ • UserPassword (로그인 암호)   │
│ • CERTI_DRIVE (인증서 드라이브) │                               │ • Clipboard Hotkey (단축키)   │
│ • formats_new.ini (클립보드포맷)│                               │ • Date Range & Filter Settings│
└────────────────────────────────┴───────────────────────────────┴───────────────────────┘
```

### 1) 로컬 파일 저장 상태정보 (`C:\자료교환클라이언트\conf\`)
- **`ftc_save.ini` (사용자 편의 로컬 캐시)**:
  - `SAVE_ID`: "아이디 저장" 체크박스 활성화 시 기억되는 사용자 계정 ID (예: `darkagebut`)
  - `MAINLAYOUT_LIST_RATE`: 상하 분할 스플리터 화면 비율 (예: `30%`, `50%`, `70%`)
  - `NETWORK_NAME`: 현재 로그인된 망 명칭 (예: `인터넷망 로그인`)
  - `CERTI_DRIVE`: 공인인증서/GPKI 토큰 드라이브 문자
- **`formats_new.ini` (클립보드 전송 허용 포맷)**:
  - `ActiveClipBoard`, `Rich Text Format`, `PowerPoint 12.0 Internal Slides`, `EnterpriseDataProtectionId` 등 14개 클립보드 MimeType 정의
- **`ftc_config.enc` (망간 연계 게이트웨이 및 암호화 설정)**:
  - 망간 통신 서버 IP, Port, 대칭키 정보 (설치 시 암호화 바이너리 형태로 봉인)

### 2) 윈도우 레지스트리 상태정보
- **`HKLM:\Software\자료교환클라이언트`**:
  - `Install_Dir`: 프로그램 설치 디렉터리 (`C:\자료교환클라이언트`)
- **`HKCR` (BHO / Explorer Context Menu)**:
  - `Hunesion_ToolBar.dll`, `BrowserSendFileSaveClient.dll` (마우스 우클릭 "자료교환으로 보내기" 쉘 확장 등록)

### 3) 서버 동기화 및 UI 관리 상태정보 (에이전트 동적 파악 대상)
망간 분리망 보안 정책상 사용자의 주요 환경설정은 로컬 레지스트리가 아닌 **중앙 FTC 인증 서버 DB에 사용자 계정별로 저장**되며, 로그인 시 UI로 로드됩니다:
- **기본 다운로드 경로 (`file_download_path`)**:
  - 사용자 PC마다 `C:\Users\{사용자}\Downloads` 또는 `D:\FTC_downloads` 등으로 다르게 설정됨.
  - **CLI 제어 핵심**: 에이전트가 하드코딩하지 않고, 실행 시 `FrmModify > tabDownloadPath`를 UIA로 열어 `file_download_path`의 `Value` 속성을 동적으로 읽어온 후 창을 닫음 (`ftc_receive_automation.py`).
- **세션 유지시간 (`txtSessionTimeout`)**:
  - 기본값 `999`분 (서버 허용 최대치).
- **비밀번호 (`oldpw`, `newpw`)**:
  - 서버 인증 DB 관리 (9~14자, 영문/숫자/특수문자 조합).
- **클립보드 전송 단축키 및 전송 대상망**:
  - `Alt + F3`, 대상: `업무망 (업무 PC)`.

---

## 5. pywinauto 기반 기능표(버튼) 자동화 제어 명세

에이전트가 GUI 화면을 전혀 캡처하거나 비전으로 해석하지 않고도 `pywinauto`와 `Win32 API`를 통해 100% CLI 기반으로 즉시 호출/제어할 수 있는 핵심 제어 명세입니다.

### 🛠️ 핵심 제어 메커니즘
```python
# 1. DevExpress TextEdit 내부 EDIT 컨트롤 값 주입 및 데이터 바인딩 동기화
def set_devexpress_text(parent_hwnd, text):
    children = []
    win32gui.EnumChildWindows(parent_hwnd, lambda ch, _: children.append(ch) or True, None)
    for ch in children:
        if "EDIT" in win32gui.GetClassName(ch).upper():
            win32gui.SendMessage(ch, win32con.WM_SETTEXT, 0, str(text))
            ctrl_id = win32gui.GetDlgCtrlID(ch)
            win32gui.SendMessage(
                parent_hwnd, win32con.WM_COMMAND, (win32con.EN_CHANGE << 16) | ctrl_id, ch
            )
            win32gui.SendMessage(
                parent_hwnd, win32con.WM_COMMAND, (win32con.EN_UPDATE << 16) | ctrl_id, ch
            )
            return True
    return False


# 2. 모달 대화상자 호출 시 파이썬 프로세스 블로킹 방지 비동기 클릭
def post_click_hwnd(hwnd):
    r = win32gui.GetWindowRect(hwnd)
    lparam = (((r[3] - r[1]) // 2) << 16) | ((r[2] - r[0]) // 2)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
    time.sleep(0.02)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)


# 3. DevExpress 리본 및 XtraGrid 행/셀 정밀 ScreenToClient 클릭
def click_uia_screentoclient(target_hwnd, uia_elem):
    rect = uia_elem.rectangle()
    cx, cy = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
    c_pt = win32gui.ScreenToClient(target_hwnd, (cx, cy))
    lparam = ((c_pt[1] & 0xFFFF) << 16) | (c_pt[0] & 0xFFFF)
    win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
    time.sleep(0.02)
    win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONUP, 0, lparam)
```

---

### 📋 주요 기능별 pywinauto 제어 상세 명세표

#### 0) 정책 및 제약사항 반영 요약
- **'보내기' 클릭 시 결재 승인창 유무**: '보내기'(`btnSend`) 클릭 시 '부서장 승인' 등 추가적인 의사결정 모달창은 뜨지 않음 (결재예외 망 또는 기본 자동 결재선 적용). 단순 확인/완료 알림 팝업만 발생하므로 자동 승인 처리 가능.
- **망간 전송 방향별 입력 제약조건**:
  - **업무망 ➡️ 인터넷망**: 전송 시 **'제목' 뿐만 아니라 '내용' 입력이 필수**임 (미입력 시 전송 불가).
  - **인터넷망 ➡️ 업무망**: '제목'만 있어도 전송 가능함.
  - **에이전트 제어 표준**: 전송 방향과 무관하게 항상 지시1에 따라 첨부파일에 대한 **'간단한 1줄 설명'을 '내용'(`txtText`)에 자동 주입**함으로써 모든 망간 정책을 100% 안전하게 통과함.

---

#### 1) 로그인 (`Action: LOGIN`)
- **대상 창**: `app.window(auto_id="FrmLogin")`
- **조작 순서**:
  1. `id_ctrl = find_child(login_win, auto_id="idTextEdit")` ➡️ `set_devexpress_text(id_ctrl.handle, user_id)`
  2. `pw_ctrl = find_child(login_win, auto_id="passTextEdit")` ➡️ `set_devexpress_text(pw_ctrl.handle, user_pw)`
  3. `login_btn = find_child(login_win, auto_id="loginLabelControl")` ➡️ `post_click_hwnd(login_btn.handle)`
- **검증 기준**: 15초 이내 `FrmFtcClientMain` 윈도우 출현 여부 확인.

#### 2) 다운로드 경로 동적 획득 (`Action: GET_DOWNLOAD_DIR`)
- **대상 창**: `FrmFtcClientMain` ➡️ `FrmModify`
- **조작 순서**:
  1. 리본의 `정보 변경` 버튼을 `click_uia_screentoclient(ribbon.handle, info_btn)`으로 클릭.
  2. `FrmModify` 대화상자 감지 후 `tabCtrlModify` 내 `다운로드 경로 변경` 탭 항목 클릭.
  3. `edit_elem = find_child(info_win, auto_id="file_download_path")`에서 `legacy_properties()["Value"]` 읽기.
  4. `cancel` ("닫기") 버튼 비동기 클릭하여 원본 설정 보존 상태로 창 종료.
- **반환값**: 현재 망간SW의 실제 다운로드 폴더 절대경로 (예: `C:\Users\user\Downloads`).

#### 3) 파일 송신 ("내게 보내기") (`Action: SEND_FILES`)
- **대상 창**: `FrmFtcClientMain` ➡️ `FrmPackFilePop` ➡️ `#32770` (OpenFileDialog)
- **조작 순서**:
  1. **전송 팝업 호출**: 리본의 `내게 보내기` 버튼 비동기 클릭 ➡️ `FrmPackFilePop` 출현 대기.
  2. **[지시 2] 분초 포함 유일ID 제목 생성 및 주입**:
     - 타임스탬프(`%Y-%m-%d %H:%M:%S`)를 포함한 유일 식별자(`TX_ID`) 생성:
       예: `망간전송 자동화 - 2026-09-05 23:55:12` (또는 `{사용자제목} - {YYYY-MM-DD HH:MM:SS}`)
     - 사용자 지정 제목 내 개행문자/공백 정제(`re.sub(r"[\r\n\t]+", " ", custom_title).strip()`)를 통해 DevExpress TextEdit 깨짐 방지.
     - `title_ctrl = find_child(send_win, auto_id="txtTitle")`
     - `set_devexpress_text(title_ctrl.handle, tx_id)` 주입.
  3. **[지시 1 & 제약조건] 전송 내용(1줄 설명) 주입**:
     - 업무망 ➡️ 인터넷망 필수 제약 대응 및 파일 요약 제공.
     - 사용자가 명시적 설명을 지정한 경우 1줄 정제(`splitlines()`, `strip()`, 최대 100자)하여 사용하되, 공백만 입력된 경우 파일 목록 기반 자동 생성으로 안전하게 fallback.
     - 미지정 시 파일 목록 기반 1줄 자동 생성 (예: `첨부파일(2개): data.csv, report.pdf`, 최대 100자).
     - `text_ctrl = find_child(send_win, auto_id="txtText")`
     - `set_devexpress_text(text_ctrl.handle, summary_line)` 주입.
  4. **파일 첨부 대화상자 제어**:
     - `btnFileOpenDialog` ("파일 추가") 비동기 클릭 ➡️ Win32 OpenFileDialog (`#32770`) 감지.
     - 파일명 입력창(`Edit`, CtrlID `1148`)에 `"" "파일1" "파일2" ""` 다중 경로 일괄 주입.
     - `open_btn` (CtrlID `1` 또는 "열기") 비동기 클릭.
  5. **첨부파일 무결성 검증**:
     - `gridAttachFile` 하위 `Row` 개수를 카운트하여 요청 파일 개수와 1:1 일치 여부 검증.
  6. **전송 실행 및 완료 승인**:
     - `btnSend` ("보내기") 비동기 클릭.
     - 부서장 승인 모달창은 뜨지 않으므로, 확인 및 완료 대화상자(`#32770`)에 대해 `확인`/`예`/`OK`/`전송` 버튼 자동 승인.
     - `FrmPackFilePop` 윈도우 소멸 확인.
- **검증 기준**: 팝업 정상 종료 후 즉시 [4) 발송 결과 이력 검증] 단계로 전이.

#### 4) [지시 3] 발송 성공여부 및 정상유무 이력 검증 (`Action: VERIFY_SENT_HISTORY`)
- **대상 창**: `FrmFtcClientMain` (`nbcLeftMenu`, `packListGridControl`, `UcPackFileInfo`)
- **조작 순서**:
  1. **보낸 파일함 이동**:
     - 좌측 네비게이션 `nbcLeftMenu`에서 `보낸 파일함` Hyperlink 탐색.
     - `click_uia_screentoclient(nbc.handle, sent_menu)` 호출하여 보낸 파일함으로 전환.
  2. **목록 최신화**:
     - 상단 `btnRefresh` ("갱신") 버튼을 비동기 클릭하여 서버 최신 송신 상태 즉시 반영.
  3. **[지시 2 매칭] 유일식별자(TX_ID) 검색 및 매칭**:
     - `packListGridControl` 내 상위 행(`Row`)들을 순회하며 `DataItem` 셀 중 `'제목'` 값 확인 (UIA `Value`, `Name`, `window_text()` 및 하위 Text 노드 다중 fallback 지원).
     - 망간SW 서버가 접두사(`[반입]`, `[반출]`)를 붙이더라도 발송 시 주입한 `TX_ID` 또는 분초 타임스탬프(`YYYY-MM-DD HH:MM:SS`)가 포함된 행을 정확히 식별.
  4. **상세 정보 로드 및 정상 유무 판정**:
     - 일치하는 행을 `click_uia_screentoclient(grid.handle, target_row)`로 클릭.
     - 1.2초 후 하단 상세 영역(`UcPackFileInfo`) 로드.
     - 행의 `'결재 상태'` 셀 및 하단 `lblApprovalListTitle` (예: `결재이력<color=#4374D9> [결재 상태 :</color> <color=#4374D9>결재완료(사후 확인)</color><color=#4374D9>]</color>`)의 HTML 태그 정제 후 상태 정밀 파싱:
       - **정상 송신**: `'결재 예외'`, `'결재 완료'`, `'결재완료(사후 확인)'`, `'기안'`, `'진행 중'` ➡️ **`SUCCESS (정상 송신 완료)`** 판정.
       - **비정상/실패**: `'반려'`, `'회수'`, `'실패'`, `'오류'`, `'거부'` ➡️ **`FAIL (송신 반려/실패)`** 판정 및 사유 기록.
     - 하단 본문 `labelContents`를 조회하여 주입된 1줄 설명 반영 여부 및 파일 송수신 감사 이력(`gridFileHistoryList`) 연동 확인.
     - 보낸 날짜, 전송 일시, 전송 파일 개수(`file_count`)를 결과 객체에 포함하여 무결성 확인.
- **검증 기준**: `TX_ID` 매칭 성공 및 결재/전송 정상 상태 확인. 타임아웃(15초) 내 미발견 시 경고 반환.

#### 5) [지시 4] 클립보드 망간 송신 (`Action: SEND_CLIPBOARD`)
- **대상 창**: `FrmFtcClientMain > ribbonControl`
- **조작 순서**:
  1. **클립보드 데이터 준비**:
     - 사용자가 CLI 위치 인자(`clipboard "텍스트"`, `send --clipboard "텍스트"`) 또는 옵션(`--text "텍스트"`)을 전달한 경우 64-bit Windows API (`OpenClipboard`, `EmptyClipboard`, `GlobalAlloc`, `GlobalLock`, `SetClipboardData`, `CF_UNICODETEXT`)를 통해 OS 클립보드에 문자열 안전 주입 (메모리 누수 방지 `GlobalFree` 예외 처리 포함).
     - 미지정 시 사용자가 사전에 복사해 둔 현재 OS 클립보드 내용(텍스트/이미지 등) 유지.
  2. **클립보드 송신 버튼 트리거**:
     - 리본 컨트롤(`AutoID: 'ribbonControl'`)에서 `Name: '클립보드 보내기'` (Button) 탐색.
     - `click_uia_screentoclient(ribbon.handle, clip_btn)` 호출.
  3. **확인/완료 팝업 승인**:
     - 전송 확인 또는 완료 대화상자(`#32770`) 출현 시 `확인`/`예` 버튼 자동 클릭.
- **검증 기준**: 클립보드 전송 완료 팝업 처리 및 성공 타임스탬프 반환.

#### 6) 수신 목록 갱신 및 0회 신규 파일 다운로드 (`Action: RECEIVE_FILES`)
- **대상 창**: `FrmFtcClientMain` (`nbcLeftMenu`, `packListGridControl`, `UcPackFileInfo`)
- **조작 순서**:
  1. 좌측 메뉴 `받은 파일함` 클릭 ➡️ 상단 `btnRefresh` ("갱신") 비동기 클릭.
  2. `packListGridControl`에서 `sorted(rows, key=lambda x: x.rectangle().top)` 정렬로 Y좌표 기준 순차 순회.
  3. 행(Row) 클릭 ➡️ 하단 `UcPackFileInfo` 상세 로드 대기 (1.5초).
  4. `gridAttachFileList`의 행들을 순회하며 `DataItem` 셀 중 `'다운로드 횟수'` 파싱:
     - `다운로드 횟수 == 0` (0회): 해당 행의 `다운로드` 버튼 셀을 `click_uia_screentoclient`로 클릭.
     - `다운로드 횟수 >= 1` (1회 이상): 재다운로드하지 않고 안전하게 스킵.
  5. 다운로드 완료 팝업 (`#32770`, "파일 다운로드 완료") 발생 시 `닫기` 버튼 비동기 클릭.
  6. 사용자가 목적지 폴더를 지정한 경우, `FileRelocatorSubagent`가 기본 다운로드 폴더에서 목적지 폴더로 즉시 파일 이동.
- **검증 기준**: 다운로드된 파일 수, 스킵된 파일 수 카운트 및 파일 크기/해시 일치 확인.

---

## 6. 결론 및 패키징 연계

본 조사를 통해 망간전송SW의 모든 UI 창, 버튼, 기능 계층구조, 로컬/서버 상태정보 및 pywinauto 제어 메커니즘이 100% 명세화되었습니다. 
이를 바탕으로 `conversation:"망간SW 스킬화5 - 패키징"` 단계에서는:
1. 에이전트가 비전(시각) 모델 없이도 본 제어 명세만을 토대로 CLI 명령어(`ftc_cli.exe send/receive`)를 호출하도록 추상화 인터페이스를 완비할 수 있습니다.
2. 타 직원 PC 배포 시 번들 파이썬(`ftc_cli.exe`) 및 단일 클릭 인스톨러(`install.bat`)로 Zero-Touch 설치를 보장할 수 있습니다.
