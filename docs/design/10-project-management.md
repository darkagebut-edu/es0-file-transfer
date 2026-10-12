# 10. 프로젝트 관리

## 1. 저장소 운영 (D-02, D-17)

| 항목 | 규칙 |
|---|---|
| 위치 | `D:\02. Anti_Gravity\ES0-file-transfer` (로컬 git만, 원격 없음) |
| 원격 | 설정하지 않는다. GitHub 공개는 별도 결정 후 진행 |
| 기본 브랜치 | `main` (항상 테스트 통과 상태) |
| 작업 브랜치 | `feat/<주제>`, `fix/<주제>`, `docs/<주제>`, `chore/<주제>`, `spike/<주제>`. 짧게 유지하고 검증 후 `main`에 병합(`--no-ff`) |
| 커밋 메시지 | Conventional Commits. `type(scope): 요약` — type: feat, fix, docs, test, refactor, build, chore. 본문 한글 허용 |
| 태그 | 릴리스마다 `vX.Y.Z` (annotated) |
| 커밋 금지 | exe, `dist/`, config.ini, 로그, 하네스 설정 백업, 개인 메모 |
| 에이전트 | 사용자 지시 없이 병합·태그·원격 추가를 하지 않는다 |

## 2. 버전 정책 (D-12)

- SemVer. `0.1.0`에서 시작. 0.x는 CLI 계약이 바뀔 수 있음을 뜻한다.
- 버전은 `pyproject.toml` 한 곳. 다른 파일에 적지 않는다.
- 올리는 기준: 계약(명령·인자·출력 필드·종료코드)을 깨면 minor(0.x 동안) / major(1.0 이후), 기능 추가 minor, 수정 patch.
- `CHANGELOG.md`는 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/) 형식. 작업 중엔 `Unreleased`에 쌓고 릴리스 때 버전 제목으로 옮긴다.
- `1.0.0` 조건: 인터넷망·업무망 실측 체크리스트 전 항목 통과, 하네스 3종 설치 확인.

## 3. 릴리스 절차

1. `main`에서 품질 게이트 통과 확인 ([09-test-strategy.md](09-test-strategy.md) §5).
2. `pyproject.toml` 버전 수정, `CHANGELOG.md` 정리 → `chore(release): vX.Y.Z` 커밋.
3. `uv run python scripts/build.py` → `uv run python scripts/release.py`.
4. 인터넷망 실측 체크리스트 수행, 결과를 `docs/test-reports/`에 기록 후 커밋.
5. `git tag -a vX.Y.Z -m "..."`.
6. zip을 업무망으로 반입 → 업무망 실측 → 결과 기록. 업무망에서 고칠 것이 나오면 인터넷망에서 수정 후 patch 릴리스.

## 4. 마일스톤 / WBS

순서대로 진행. 각 마일스톤은 별도 작업 브랜치에서 하고 끝나면 `main` 병합.

| 마일스톤 | 작업 | 산출물 | 완료 기준 | 버전 |
|---|---|---|---|---|
| **M0 기반·스파이크** | uv 프로젝트, pyproject, ruff/mypy/pytest/pre-commit, 빈 패키지·빌드 스크립트 뼈대. 스파이크: 실물 망간SW로 `window_mode` 3종에서 로그인·리본 클릭·파일 대화상자·그리드 클릭 동작 확인 | 저장소 골격, `docs/spikes/window-mode.md` | `uv run pytest` 통과(빈 테스트), 빌드된 exe가 `--help` 출력, 스파이크 결론으로 기본 창 모드 결정 | — |
| **M1 명세** | `core/models.py`, `core/errors.py`, `schema`·`version` 명령, `skill/SKILL.md`·`skill/references/cli.md` | 스키마, SKILL.md | 계약 테스트: `schema`, `version` | 0.1.0 |
| **M2 코어** | `validate`, `selection`, `naming`, `approval`, `ids`, `infra/config`, `audit_log`, `lock`, `relocate`, `FakeFtcDriver`, 서비스 계층 전부(가짜 드라이버 기준) | 전 명령이 가짜 드라이버로 동작 | 단위·계약 테스트 전수 통과 | 0.2.0 |
| **M3 UIA 기초** | `session`(실행·연결·로그인·창 모드·응답없음), `win32` 헬퍼, `internet` 프로필, `settings get/set`, `history`, `doctor --dump-ui` | 읽기 계열 실물 동작 | 실측 L-01~03, L-12, L-13, L-15~17 | 0.3.0 |
| **M4 송신** | `send`, `clipboard` UIA 구현 | | 실측 L-04~07, L-11 | 0.4.0 |
| **M5 수신** | `receive` UIA 구현, 다운로드 감지·이동 | | 실측 L-08~10, L-14 | 0.5.0 |
| **M6 설치·진단** | `setup config`, `setup install` (antigravity, claude, opencode), `doctor` 전 항목 | | 실측 L-18 (인터넷망 2종) | 0.6.0 |
| **M7 패키징·업무망** | 릴리스 zip, 서드파티 고지, 업무망 반입, `intranet` 프로필 확정, opencode 실측 | `docs/legacy/ui-diff-intranet.md`, 업무망 테스트 보고서 | 양쪽 망 체크리스트 전 항목 | 1.0.0 |

```mermaid
flowchart LR
    M0["M0 기반·스파이크"] --> M1["M1 명세"] --> M2["M2 코어"] --> M3["M3 UIA 기초"] --> M4["M4 송신"] --> M5["M5 수신"] --> M6["M6 설치·진단"] --> M7["M7 패키징·업무망"]
```

M0 스파이크 결과가 [05-control-flow.md](05-control-flow.md)의 창 모드 가정과 다르면, M1 시작 전에 설계문서를 먼저 고친다.

## 5. 작업 완료 기준 (Definition of Done)

작업 1건(브랜치 1개)이 끝났다고 말하려면:

- [ ] 단위·계약 테스트 추가·통과, ruff·mypy 오류 0
- [ ] 바뀐 명령의 계약이 `06-cli-contract.md`, `skill/SKILL.md`, `skill/references/`, `schema` 출력에서 일치
- [ ] `CHANGELOG.md` `Unreleased`에 항목 추가
- [ ] UIA 코드를 바꿨다면 해당 실측 항목 수행·기록
- [ ] 배포 문서에 버전 번호 없음
- [ ] 커밋 메시지 규칙 준수, 금지 파일 미포함

## 6. 역할

| 역할 | 담당 | 책임 |
|---|---|---|
| 제품 책임 | 사용자 | 범위·우선순위 결정, 설계 승인, 병합·릴리스 승인, 업무망 실측 |
| 개발 | AI 에이전트 (Antigravity / Claude Code) | 브랜치 단위 구현, 테스트, 문서 동시 갱신, 결과 보고 |
| 업무망 운영 | 사용자 + opencode | 설치, 실측, UI 차이 덤프 수집 |

## 7. 문서 관리

| 문서 | 갱신 시점 |
|---|---|
| `docs/design/*` | 설계가 바뀔 때. 결정은 `12-decisions.md`에 추가 |
| `skill/SKILL.md`, `skill/references/` | 계약이 바뀌는 같은 커밋 |
| `README.md` | 설치·사용 방법이 바뀔 때 |
| `CHANGELOG.md` | 모든 사용자 관점 변경 |
| `docs/test-reports/` | 실측할 때마다 |
| `AGENTS.md` | 개발 규칙·명령이 바뀔 때 |
