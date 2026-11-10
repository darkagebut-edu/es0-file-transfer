# ES0-file-transfer 설계문서 색인

상태: **구현 및 인터넷망·업무망 양방향 실측 검증 완료**. 모든 설계 명세가 `src/es0_file_transfer` 및 65종 자동화 테스트로 구현되었다.

## 읽는 순서

| # | 문서 | 내용 | 주 독자 |
|---|---|---|---|
| 01 | [01-requirements.md](01-requirements.md) | 목표·범위·기능/비기능 요구사항 | 전원 |
| 02 | [02-user-scenarios.md](02-user-scenarios.md) | 행위자, 사용자 시나리오 10종 | 전원 |
| 03 | [03-architecture.md](03-architecture.md) | 인간-에이전트-래퍼(레거시) 구조, 계층, 모듈 배치 | 개발 |
| 04 | [04-data-flow.md](04-data-flow.md) | 파일·설정·로그 데이터 흐름도 | 개발 |
| 05 | [05-control-flow.md](05-control-flow.md) | 명령 파이프라인, 시퀀스, 세션 상태기계 | 개발 |
| 06 | [06-cli-contract.md](06-cli-contract.md) | 명령·인자·JSON 출력·오류코드 계약 | 개발·에이전트 |
| 07 | [07-tech-stack.md](07-tech-stack.md) | 언어·라이브러리·도구·빌드 | 개발 |
| 08 | [08-configuration.md](08-configuration.md) | config.ini, 망별 프로필, 설치 경로 | 개발·운영 |
| 09 | [09-test-strategy.md](09-test-strategy.md) | 3계층 테스트, 실측 체크리스트 | 개발 |
| 10 | [10-project-management.md](10-project-management.md) | Git 운영, 버전, 릴리스, 마일스톤/WBS, 완료 기준 | 전원 |
| 11 | [11-risks.md](11-risks.md) | 위험 등록부 | 전원 |
| 12 | [12-decisions.md](12-decisions.md) | 결정 기록(ADR), 가정, 미결 사항 | 전원 |

## 참고 자료

- [../legacy/](../legacy/) — 이전 프로젝트(rda-file-transfer v2)에서 가져온 망간SW UI 분석 자료. 새 코드의 근거 자료로만 쓰며, v2 코드는 가져오지 않는다.

## 용어

| 용어 | 뜻 |
|---|---|
| 망간SW / 레거시 | 휴네시온 i-oneNet 자료교환클라이언트 `FTC_Client_Main.exe` (.NET WinForms + DevExpress 14.2) |
| 래퍼 | 본 프로젝트의 CLI `es0-file-transfer.exe`. 레거시를 감싸고 에이전트에게 유일한 창구 역할을 한다 |
| 에이전트 | 래퍼를 호출하는 AI 코딩 에이전트 (Antigravity, Claude Code, opencode) |
| 인터넷망 / 업무망 | 망분리된 두 네트워크. 양쪽 PC에 같은 망간SW와 같은 래퍼 exe가 설치된다 |
| 프로필 | 망별 UI 차이를 담은 코드 내 설정 묶음 (`internet`, `intranet`) |
| TX_ID | 송신 1건을 식별하는 제목 문자열 `망간전송 자동화 - YYYY-MM-DD HH:MM:SS` |
| post_id / file_id | 받은 파일함 게시물·첨부파일을 식별하기 위해 래퍼가 계산하는 해시 키 |
