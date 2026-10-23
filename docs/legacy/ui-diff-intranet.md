# 인터넷망 vs 업무망 망간SW (`FTC_Client_Main.exe`) UI 실측 비교

본 문서는 `doctor --dump-ui` 및 업무망(`opencode`)·인터넷망(`Antigravity`) 교차 실측을 통해 확인된 망별 UI 식별자 비교 결과다.

## 1. 최상위 윈도우 및 프로필 차이

| 구분 | 인터넷망 (`internet`) | 업무망 (`intranet`) | 비고 |
|---|---|---|---|
| 실행 파일 | `FTC_Client_Main.exe` | `FTC_Client_Main.exe` | 동일한 .NET WinForms + DevExpress 14.2 클라이언트 |
| 로그인 창 제목 (`login_title_re`) | `인터넷망 로그인` | `(업무망\|망간\s*자료전송)\s*로그인` | 업무망 로그인 창 제목 매칭 |
| 메인 창 제목 (`main_title_re`) | `.+ 님의 인터넷망 자료전송` | `.+ 님의 업무망 자료전송` | 사용자명 포함 타이틀 |
| 사유 입력 필수 (`desc_required`) | `False` | `True` | 업무망 → 인터넷망 반출 시 사유 필수 |
| 대상 망 체크박스 (`target_network_checkbox`) | `chkNetwork_01` (`업무망`) | `chkNetwork_01` (`인터넷망`, 기본 체크됨) | 동일한 `AutomationId` 사용 |
| Win32 창 클래스명 | `WindowsForms10.Window.8.app.0.bf7771_r8_ad1` | `WindowsForms10.Window.8.app.0.bf7771_r8_ad1` | 모달 알림 팝업도 동일 클래스를 공유하므로 팝업 필터링 시 범용 `WindowsForms10.*` 클래스 스킵 금지 |

## 2. 주요 화면별 `AutomationId` (인터넷망·업무망 공통)

- **메인 화면 (`FrmFtcClientMain`)**:
  - 리본 컨트롤: `ribbonControl` (`내게 보내기`, `클립보드 보내기`, `정보 변경`)
  - 좌측 내비게이션: `nbcLeftMenu` (`받은 파일함`, `보낸 파일함`)
  - 새로고침 버튼: `btnRefresh`
  - 상단 요약 라벨: `lblFileInfo` (받은 파일함 전체 건수/용량 표시)
  - 게시물 목록 그리드: `packListGridControl`
- **하단 상세 패널 (`UcPackFileInfo` — 게시물 행 클릭 시 동적 로드)**:
  - 상세 패널 컨테이너: `UcPackFileInfo`
  - 첨부파일 그리드: `gridAttachFileList`
  - 게시물 제목/보낸날짜/보낸사람 라벨: `labelTitle`, `labelSendDate`, `labelSendName`
  - 현재 게시물 첨부 개수 라벨: `labelAttatchFile`
  - 일괄 받기 버튼: `btnAllDownload`
- **송신 팝업 (`FrmPackFilePop`)**:
  - 제목/내용 입력: `txtTitle`, `txtText`
  - 파일 추가 버튼: `btnFileOpenDialog`
  - 첨부 개수 라벨 및 그리드: `lbFileCount`, `gridAttachFile`
  - 전송 실행 버튼: `btnSend`
- **파일 열기 대화상자 (`#32770`)**:
  - 업무망 Windows 10/11 표준 `IFileDialog`에서는 경로 입력 `Edit(cid=1148)` 컨트롤이 `ComboBoxEx32(cid=1148) > ComboBox(cid=1148) > Edit(cid=1148)` 3단계 깊이로 중첩될 수 있으므로 재귀 탐색(`find_deep_edit`)을 수행한다.
- **환경설정 팝업 (`FrmModify` — `정보 변경`)**:
  - 탭 컨테이너: `tabCtrlModify` (`세션 시간 변경`, `다운로드 경로 변경`, `비밀번호 변경`)
  - 입력 컨트롤: `txtSessionTimeout`, `file_download_path`
  - 버튼: `save` (`수정`), `cancel` (`닫기`)
