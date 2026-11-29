# AGENTS.md — ES0-file-transfer 개발 규칙

이 저장소에서 작업하는 모든 AI 에이전트(Antigravity, Claude Code, opencode 등)가 따르는 규칙이다.

## 1. 먼저 읽을 것

1. [docs/design/00-index.md](docs/design/00-index.md) — 설계 전체
2. [docs/design/06-cli-contract.md](docs/design/06-cli-contract.md) — 구현해야 할 계약
3. [docs/design/10-project-management.md](docs/design/10-project-management.md) — 마일스톤과 완료 기준
4. [docs/legacy/](docs/legacy/) — 망간SW UI 실측 자료 (참고용, v2 코드는 가져오지 않는다)

## 2. 절대 규칙

1. **원격 push 승인 필수.** 원격 저장소(`origin`: `https://github.com/darkagebut-edu/es0-file-transfer.git`)가 연결되어 있으나, 사용자가 명시적으로 지시하기 전에는 `git push`를 하지 않는다.
2. **병합·태그는 사용자 승인 후.** 작업은 `feat/…`, `fix/…` 등 브랜치에서 하고, `main` 병합과 `vX.Y.Z` 태그는 사용자가 승인한 뒤에 한다.
3. **자연어 파싱 코드 금지.** 래퍼 코드는 "어제", "13시쯤" 같은 표현을 해석하지 않는다. ISO 8601·정규식·ID만 받는다.
4. **버전은 `pyproject.toml` 한 곳.** 소스·SKILL.md·README에 버전 번호를 적지 않는다. 예시는 `X.Y.Z`.
5. **계약과 문서는 같은 커밋에서.** 명령·인자·출력 필드·종료코드를 바꾸면 `docs/design/06-cli-contract.md`, `skill/SKILL.md`, `skill/references/`, 스키마 스냅샷, `CHANGELOG.md`를 함께 고친다.
6. **커밋 금지 파일**: exe, `dist/`, `build/`, `config.ini`, 로그, `*.es0bak-*`.
7. **비밀번호 취급 금지.** config.ini의 `user_pw`를 읽어 출력하거나, 사용자에게 비밀번호를 묻지 않는다.
8. **포커스 탈취 금지.** `SetForegroundWindow`, `SW_HIDE`를 쓰지 않는다 ([05-control-flow.md](docs/design/05-control-flow.md) §2).

## 3. 코드 규칙

- 계층 의존: `cli → services → core / ports / infra`. `core`는 pywinauto·pywin32를 import하지 않는다.
- 망간SW 화면 식별자(AutoId, 창 제목, 메뉴 이름)는 `adapters/uia/profiles/`에만 둔다.
- 모든 예외는 `core/errors.py`의 오류코드로 변환한다. 새 오류코드는 계약 문서 표에 먼저 추가한다.
- 출력은 `cli/envelope.py`를 거친다. `print()` 직접 호출 금지.

## 4. 커밋

- Conventional Commits: `feat(receive): --on-conflict 옵션 추가`. type: feat, fix, docs, test, refactor, build, chore.
- 본문은 한글 허용. 무엇을 왜 바꿨는지 쓴다.

## 5. 명령 (M0에서 확정 후 갱신)

```powershell
uv sync
uv run pytest -m "not live"
uv run ruff check . ; uv run ruff format --check .
uv run mypy src
```

## 6. 완료 보고

작업을 끝냈다고 보고하기 전에 [10-project-management.md](docs/design/10-project-management.md) §5 완료 기준을 확인하고, 실행한 검증 명령과 결과를 보고에 포함한다.
