# 09. 테스트 전략

## 1. 3계층 (D-13)

```mermaid
flowchart TB
    U["① 단위 tests/unit: core, infra 순수 로직"] --> C["② 계약 tests/contract: cli → services → FakeFtcDriver"]
    C --> L["③ 실측 tests/live: 실물 망간SW, 수동 실행"]
```

| 계층 | 대상 | 망간SW | 실행 시점 | 목표 |
|---|---|---|---|---|
| ① 단위 | `core/*`, `infra/config`, `infra/relocate`, `infra/lock`, `infra/harness`(임시 폴더) | 불필요 | pre-commit, 매 커밋 | 분기 커버리지 90% 이상 (`core`) |
| ② 계약 | 명령 전체: 인자 → stdout/stderr JSON → 종료코드 | 불필요 (가짜 드라이버) | pre-commit, 매 커밋 | 명령 × 성공·오류 경로 전수 |
| ③ 실측 | `UiaFtcDriver` + 실물 | 필요 | 기능 완료 시, 릴리스 전, 양쪽 망 | 체크리스트 전 항목 통과 |

## 2. 단위 테스트 필수 목록

| 모듈 | 케이스 |
|---|---|
| `validate` | 제어문자·U+FFFD·와일드카드·깨진 따옴표 거부, 상대경로 변환, ISO 형식 3종 수용, 자연어(`어제`, `13시쯤`) 거부, since>until 거부, 정규식 오류·길이 초과 |
| `selection` | 필터 없음 → 횟수 0만, 필터 있음 → 횟수 무관, 한도 도달 skip, `--max` 자르기(최신순), 필터 AND 결합, `--id`가 post/file 둘 다 수용 |
| `naming` | TX_ID 형식, 설명 자동 생성·100자 자르기·개행 치환, 충돌 접미사 형식 |
| `approval` | 매핑표 전 항목 + 알 수 없는 문자열 → unknown, HTML 태그 정화 |
| `ids` | 같은 입력 → 같은 ID, 필드 하나 바뀌면 다른 ID |
| `config` | 우선순위 4단계, 열거·범위 오류, 알 수 없는 키 경고, user_pw 마스킹 |
| `relocate` | 새 파일 감지, 크기 안정화, 충돌 정책 3종, `(1)` 접미사 대응, 시간초과 |
| `harness` | 권한 병합 멱등, 백업 생성, JSONC 파싱 실패 시 무수정 |
| `audit_log` | 비밀번호·클립보드 원문 미기록 |
| 문서 | 배포 문서(`skill/**`, `README.md`)에 `pyproject.toml`의 현재 버전 문자열이 나타나지 않음. 예시는 `X.Y.Z` 사용. `CHANGELOG.md`, `docs/design/`(계획 문서)는 제외 (D-12) |

## 3. 계약 테스트

`FakeFtcDriver`는 시나리오(받은 파일함 게시물, 보낸 파일함 행, 설정값, 주입할 예외)를 받아 동작한다. 테스트는 `cli.main(argv)`를 직접 호출해 stdout·stderr·종료코드를 검사한다.

필수 시나리오:
- 각 명령 성공 → stdout이 `schema` 출력 스키마로 검증 통과, stderr 비어 있음.
- 각 오류코드 → stderr 봉투 스키마 통과, 종료코드 표와 일치, stdout 비어 있음 (`E_PARTIAL` 제외).
- `--dry-run` → 드라이버의 상태 변경 메서드(`send_to_me`, `download`, `set_settings`, `send_clipboard`) 호출 0회.
- `--fields` → 지정 필드만 남음.
- 잠금 점유 상태 → `E_BUSY`.
- 스키마 스냅샷: `schema` 출력이 바뀌면 테스트 실패 → 의도한 변경이면 스냅샷 갱신 + CHANGELOG 기록.

## 4. 실측 테스트

- `@pytest.mark.live` 표식. 기본 실행에서 제외(`-m "not live"`가 기본).
- 실행 전 조건: config.ini 계정 설정, 테스트 전용 소형 파일(`tests/live/fixtures/`), 받은 파일함에 테스트 게시물 존재.
- 다운로드 횟수를 소모하므로 수신 실측은 직전 송신한 테스트 게시물만 대상으로 한다(`--title-contains <TX_ID>`).

### 실측 체크리스트 (양쪽 망 각각 수행, 결과를 `docs/test-reports/YYYY-MM-DD-<망>.md`에 기록)

| ID | 항목 | 기대 |
|---|---|---|
| L-01 | 망간SW 미실행 상태에서 `settings get` | 최소화로 실행, 로그인, 값 반환, 포커스 안 뺏김 |
| L-02 | 망간SW 실행·로그인 상태에서 `settings get` | 재로그인 없이 반환 |
| L-03 | 실행 중 다른 앱에서 타이핑 지속 | 입력이 끊기지 않음 |
| L-04 | `send` 파일 1개 | approved/pending, 보낸 파일함에 TX_ID |
| L-05 | `send` 폴더(하위 3개 파일) | count=3, 첨부 행 수 일치 |
| L-06 | `send` 한글·공백 포함 경로 | 성공 |
| L-07 | `send` 정책 차단 파일(.exe) | `E_LEGACY_REJECTED`, 팝업 문구 포함 |
| L-08 | `receive --dry-run` | 다운로드 횟수 변화 없음 |
| L-09 | `receive --title-contains <L-04 TX_ID>` | 파일 이동, SHA-256이 L-04와 일치 |
| L-10 | `receive` 같은 파일 재수신, `--on-conflict` 3종 | 정책대로 동작 |
| L-11 | `clipboard --text-file` | 상대 망에서 클립보드 수신 확인 |
| L-12 | `settings set --session-timeout` | after 값 반영 |
| L-13 | `history --limit 5` | 5건, 결재 상태 매핑 |
| L-14 | 래퍼 2개 동시 실행 | 하나는 `E_BUSY` |
| L-15 | 망간SW 응답 없음 상태(강제 정지) | 종료 후 재실행 또는 `E_LEGACY_HUNG` |
| L-16 | 잘못된 비밀번호 | `E_AUTH`, 재시도 없음 |
| L-17 | `doctor`, `doctor --dump-ui` | 전 항목 보고, 덤프 파일 생성 |
| L-18 | `setup install --target <해당 하네스>` 2회 | 두 번째는 변경 없음, 권한으로 승인 팝업 없이 실행 |
| L-19 | `window_mode` 3종 각각 L-04, L-09 | 기본값 결정 근거 기록 (M0 스파이크) |

## 5. 품질 게이트

| 게이트 | 조건 |
|---|---|
| pre-commit | ruff check, ruff format --check, mypy, 단위+계약 테스트 통과 |
| main 병합 | 위 + 변경된 명령의 계약 문서·SKILL.md·CHANGELOG 갱신 |
| 태그(릴리스) | 위 + 실측 체크리스트: 인터넷망 전 항목, 업무망은 v1.0.0부터 전 항목 |
