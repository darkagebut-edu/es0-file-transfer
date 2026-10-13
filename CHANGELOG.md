# Changelog

형식: [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/), 버전: [SemVer](https://semver.org/lang/ko/).

## [Unreleased]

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
