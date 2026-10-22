# Changelog

형식: [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/), 버전: [SemVer](https://semver.org/lang/ko/).

## [Unreleased]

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
