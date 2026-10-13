# Changelog

형식: [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/), 버전: [SemVer](https://semver.org/lang/ko/).

## [Unreleased]

### Added
- 설계문서 `docs/design/` 13종 (요구사항, 시나리오, 아키텍처, 데이터·제어 흐름, CLI 계약, 기술스택, 설정, 테스트, 프로젝트 관리, 위험, 결정 기록)
- 이전 프로젝트의 망간SW UI 분석 자료 `docs/legacy/`
- 저장소 규칙 `AGENTS.md`, MIT 라이선스

### Changed
- `receive`: `--dest` 인자를 선택(optional)으로 변경 (기본값: 망간SW 다운로드 폴더). 목적지가 다운로드 폴더와 일치하거나 생략된 경우 불필요한 파일 이동 및 중복 접미사 `(1)` 부여를 생략하고 제자리에서 처리하도록 개선.
- `infra/relocate`: `source_file`과 `dest_dir`이 동일한 디렉터리인 경우 `shutil.move` 및 충돌 이름 변경 없이 그대로 반환하도록 최적화.
