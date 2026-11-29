# Changelog

형식: [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/), 버전: [SemVer](https://semver.org/lang/ko/).

## [Unreleased]

## [0.2.1] - 2026-10-23

### Changed
- **GitHub 단일 저장소 전환 및 배포 구성 정리**: 공공 GitLab 링크를 제거하고 GitHub(`darkagebut-edu/es0-file-transfer`) 단일 기준으로 `README.md`, `LICENSE`, `AGENTS.md`를 현행화하였으며, 불필요한 `mock_data/` 및 관련 문서·패키징 참조를 제거.

### Added
- **인터넷망(`internet`)·업무망(`intranet`) 통합 UI 프로필 스키마 확장**: `UiProfile`(`base.py`, `internet.py`, `intranet.py`)에 리본·내비게이션·메인 그리드·상세 패널(`UcPackFileInfo`)·송신 팝업(`FrmPackFilePop`)·로그인(`FrmLogin`)·환경설정(`FrmModify`) 컨트롤 `AutomationId` 및 탭 명칭을 통합 정의하고, `driver.py` 및 `session.py`의 모든 하드코딩 식별자를 `self.profile.*` 참조로 일원화.
- **UI 진단 덤프(`doctor --dump-ui`) 확장**: 최상위 자식뿐만 아니라 `descendants` 컨트롤 트리 및 프로세스 내 전체 열린 윈도우 목록을 함께 덤프하여 망간 UI 분석 편의성 향상.
- **업무망 UI 실측 비교 문서 추가**: `docs/legacy/ui-diff-intranet.md`에 인터넷망·업무망 UI 식별자 및 구조 비교 결과 기록.

### Fixed
- **업무망 파일 열기 대화상자(`#32770`) 중첩 Edit 컨트롤 탐색 개선**: 업무망 Windows `IFileDialog`의 `ComboBoxEx32 > ComboBox > Edit(cid=1148)` 3단계 중첩 구조를 위한 재귀 탐색(`find_deep_edit`) 및 대화상자 열기/닫기 대기 시간(15초/3.0초) 적용.
- **범용 WinForms 클래스명으로 인한 모달/완료 팝업 닫기 누락 방지**: `win32._get_window_classes()`에서 범용 `WindowsForms10.*` 클래스명을 스킵 대상에서 제외하여, 완료/알림 팝업이 메인 폼으로 오인되어 닫히지 않는 현상 차단.
- **수신(`receive`) 시 게시물 행 재선택 정확도 및 다운로드 폴링 복원력 강화**: 제목에 날짜 문자열이 포함된 게시물 다운로드 시 다른 행의 날짜 셀과 오매칭되던 버그를 수정(`_post_row_index` 캐시 및 정확한 제목 매칭 적용)하고, 다운로드 대기 중 팝업 자동 닫기 및 재시도 콜백(`on_poll`) 추가.
- **망간SW 프로세스 기동 시 파이프 블로킹 및 트레이 좀비 프로세스 정리**: `FTC_Client_Main.exe` 실행 시 표준 입출력 핸들(`DEVNULL`, `close_fds=True`)을 분리하여 호출 셸 블로킹을 방지하고, 창이 없는 트레이 잔류 프로세스 감지 시 자동 재기동하도록 개선.

## [0.2.0] - 2026-10-22

### Changed
- **방안 A (에이전트 1-shot 실행 및 경량화)**: `SKILL.md` 및 CLI 계약에서 `receive` 실행 전 의무적이던 2단계 `--dry-run` 선행 규칙을 제거하고, 사용자가 목록 확인만 요청한 경우가 아니면 1-shot으로 즉시 수신하도록 변경.
- **방안 B-1 (`receive` 시 환경설정 팝업 조회 제거)**: `receive` 실행 시마다 `FrmModify`(환경설정) 창을 열어 다운로드 경로를 읽던 병목(~5초)을 제거하고 `config.ini` / `settings_cache.json` / 기본 `Downloads` 경로를 즉시 사용하도록 최적화.
- **방안 B-2 (`list_inbox` 행 클릭 전 사전 필터링)**: 받은 파일함 그리드(`packListGridControl`) 행 셀에서 제목·보낸날짜·첨부수를 먼저 읽어 `--title-contains`, `--since`, `--until` 조건에 맞지 않는 행은 클릭(상세 조회)을 건너뛰도록 개선(15~25초 단축).
- **방안 B-3 (고정 `sleep` 제거 및 고속 폴링 전환)**: `send_to_me`, `_switch_nav_menu`, `list_inbox`, `download`, `wait_new_file`, `send_service`의 고정 대기를 0.1~0.2초 단위 조기 종료(early-exit) 폴링으로 전환(6~8초 단축).
- **방안 B-4 (`--onedir` 빌드 전환)**: PyInstaller 빌드를 `--onedir` 방식으로 전환하여 매 호출 시 임시 폴더 압축 해제 오버헤드(~3.5초) 제거.
- **조건 3 (`--dest` 기본 생략 가이드 강화)**: 사용자가 별도 폴더 이동을 명시하지 않으면 `--dest`를 생략하여 망간SW 기본 다운로드 폴더에 그대로 유지하고 불필요한 파일 이동·이름 변경(`(1)`)을 방지하도록 문서 및 스킬 지침 현행화.

### Fixed
- **조건 4 (다중 첨부파일 다운로드 누락 버그 수정)**: 한 게시물에 여러 개의 첨부파일(예: 3개)이 있을 때 첫 번째 파일만 다운로드되고 2·3번째 파일 다운로드가 실패하던 문제를 해결(`gridAttachFileList`의 `row N` 셀 그룹핑 개선, 2행 뷰포트 초과 시 스크롤 처리, 게시물 행 재클릭으로 인한 포커스 초기화 방지, 첫 번째 파일 다운로드 완료 팝업 즉시 닫기).
- **조건 5 (망간완료 얼랏창 잔류 및 창 정리 누락 수정)**: `opencode` 등 실행 환경에서 다운로드/전송 완료 알림창(WinForms 모달/얼랏 팝업)이 닫히지 않고 화면을 가리던 문제를 수정(`STATIC` 텍스트 컨트롤 오매칭 방지, 완료/알림 팝업 감지 및 `WM_CLOSE` 폴백 추가, 명령 종료 시 잔여 팝업 일괄 정리 및 메인 창 최소화 `cleanup()` 적용).

## [0.1.1] - 2026-10-13

### Changed
- `receive`: `--dest` 인자를 선택(optional)으로 변경 (기본값: 망간SW 다운로드 폴더). 목적지가 다운로드 폴더와 일치하거나 생략된 경우 불필요한 파일 이동 및 중복 접미사 `(1)` 부여를 생략하고 제자리에서 처리하도록 개선.
- `receive`: `--dest` 인자가 디렉터리가 아닌 기존 파일일 때 `E_INPUT`으로 사전 검증하고, 빈 문자열 경로 입력 시 `E_INPUT`을 반환하도록 입력 검증 강화.
- `infra/paths` & `infra/relocate`: `is_same_path` 헬퍼를 추가하여 상대 경로(`.`), 별칭 등 다양한 경로 표현에서도 동일 디렉터리 여부를 안전하게 판별하고 제자리 처리가 올바르게 동작하도록 최적화.

## [0.1.0] - 2026-10-12

### Added
- 설계문서 `docs/design/` 13종 (요구사항, 시나리오, 아키텍처, 데이터·제어 흐름, CLI 계약, 기술스택, 설정, 테스트, 프로젝트 관리, 위험, 결정 기록)
- 이전 프로젝트의 망간SW UI 분석 자료 `docs/legacy/`
- 저장소 규칙 `AGENTS.md`, MIT 라이선스
- FTC/i-oneNet 망간자료전송 자동화 핵심 파이프라인 (UIA 드라이버, send, receive, clipboard, history, settings, doctor, setup)
