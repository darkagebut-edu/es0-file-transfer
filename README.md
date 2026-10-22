# ES0-file-transfer

AI 에이전트가 망분리 환경(인터넷망 ↔ 업무망)의 망간자료전송 클라이언트를 사람 개입 없이 조작하게 하는 CLI 래퍼 + 에이전트 스킬.

> 상태: **설계 단계**. 코드는 아직 없다. 설계문서: [docs/design/00-index.md](docs/design/00-index.md)

```mermaid
flowchart LR
    Human((인간)) -- "자연어" --> Agent{"에이전트"}
    subgraph Wrapper ["래퍼 es0-file-transfer.exe"]
        direction TB
        Gate["CLI 창구"]
        Legacy[("망간SW")]
        Gate -- "UI 자동화" --> Legacy
        Legacy -.-> Gate
    end
    Agent -- "구조화 인자" --> Gate
    Gate -- "JSON / 종료코드" --> Agent
```

## 기능 (예정)

| 명령 | 기능 |
|---|---|
| `send` | 파일·폴더 "내게 보내기" + 결재 상태 확인 |
| `receive` | 받은 파일함에서 조건에 맞는 첨부를 다운로드 (기본: 망간SW 다운로드 폴더 유지, `--dest` 지정 시 이동) |
| `clipboard` | 텍스트 클립보드 송신 |
| `settings` | 다운로드 경로·세션 시간 조회·변경 |
| `history` | 보낸 파일함 이력 |
| `doctor`, `setup` | 진단, 설정 생성, 하네스(Antigravity·Claude Code·opencode) 설치 |
| `schema`, `version` | 입출력 JSON Schema, 버전 |

## 원칙

- 래퍼는 자연어를 해석하지 않는다. 에이전트가 ISO 8601 시각·정규식·경로로 바꿔 넘긴다.
- 출력은 stdout JSON 하나, 오류는 stderr JSON + 종료코드.
- 상태를 바꾸는 명령은 `--dry-run`을 지원한다.

## 고지

이 프로젝트는 휴네시온 및 i-oneNet 제품과 관계없는 비공식 도구다. 망간SW 바이너리는 포함하지 않는다. 각 상표는 해당 소유자의 것이다.

## 라이선스

[MIT](LICENSE)
