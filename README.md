# ES0-file-transfer (스킬_망간전송)

**망분리 환경(인터넷망 ↔ 업무망) 행정업무 자동화를 위한 AI 에이전트 망간자료전송 스킬 및 CLI 래퍼**

> **상태**: 구현 및 인터넷망·업무망 양방향 실측 검증 완료 (단위·계약 자동화 테스트 65종 100% 통과)  
> **공공 GitLab 저장소**: [`https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer`](https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer)  
> **최신 릴리스 다운로드 (권장)**: [`https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer/-/releases/permalink/latest`](https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer/-/releases/permalink/latest)
> - **올인원 배포 패키지 (`es0-file-transfer-win64-all-in-one.zip`)**: 단독 실행 바이너리(`dist/es0-file-transfer.exe` + `_internal/`) + 오프라인 휠(`wheels/`) + 모의데이터(`mock_data/`) + 전체 소스·테스트 포함 ([직접 다운로드](https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer/-/releases/permalink/latest/downloads/es0-file-transfer-win64-all-in-one.zip))
> - **경량 단독 실행 패키지 (`es0-file-transfer-win64-standalone.zip`)**: Python 무설치 PC 즉시 구동용 실행 파일 + 스킬(`skill/`) + 모의데이터(`mock_data/`) ([직접 다운로드](https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer/-/releases/permalink/latest/downloads/es0-file-transfer-win64-standalone.zip))

---

## 목차

1. [과제 개요 및 개발 배경](#1-과제-개요-및-개발-배경)
2. [상세 설계 내역 (Architecture & Engineering Specs)](#2-상세-설계-내역-architecture--engineering-specs)
   - [2.1 7대 Agent-First 설계 원칙](#21-7대-agent-first-설계-원칙)
   - [2.2 3-Tier 개념도 및 6계층 클린 아키텍처](#22-3-tier-개념도-및-6계층-클린-아키텍처)
   - [2.3 데이터 흐름도(DFD) 및 송수신 처리 파이프라인](#23-데이터-흐름도dfd-및-송수신-처리-파이프라인)
   - [2.4 제어 흐름, 세션 상태기계 및 포커스 비탈취 백그라운드 제어](#24-제어-흐름-세션-상태기계-및-포커스-비탈취-백그라운드-제어)
   - [2.5 인터넷망·업무망 듀얼 프로필(UiProfile) 및 실측 UI 식별자 설계](#25-인터넷망업무망-듀얼-프로필uiprofile-및-실측-ui-식별자-설계)
   - [2.6 CLI 입출력 계약(JSON Envelope) 및 오류·종료코드 명세](#26-cli-입출력-계약json-envelope-및-오류종료코드-명세)
3. [구동 안내서 (심사위원 및 사용자 실행 가이드)](#3-구동-안내서-심사위원-및-사용자-실행-가이드)
   - [3.1 실행 환경](#31-실행-환경)
   - [3.2 설치·실행 절차 (단계 1 ~ 단계 4)](#32-설치실행-절차-단계-1--단계-4)
   - [3.3 LLM 연결 설정 (행안부 AI 공통기반 모델 연동 및 교체)](#33-llm-연결-설정-행안부-ai-공통기반-모델-연동-및-교체)
   - [3.4 모의데이터 안내 (mock_data 3종 및 FakeFtcDriver)](#34-모의데이터-안내-mock_data-3종-및-fakeftcdriver)
   - [3.5 기능 사용 순서 (핵심 흐름 1 ~ 3)](#35-기능-사용-순서-핵심-흐름-1--3)
   - [3.6 알려진 제약 사항 및 오픈소스 라이선스](#36-알려진-제약-사항-및-오픈소스-라이선스)
4. [설계 문서 색인](#4-설계-문서-색인)

---

## 1. 과제 개요 및 개발 배경

### 가. 개발물 개요

| 항목 | 내용 |
| :--- | :--- |
| **과제명 (도구 이름)** | **ES0-file-transfer : 망분리 환경(인터넷망 ↔ 업무망) 행정업무 자동화를 위한 AI 에이전트 망간자료전송 스킬 및 CLI 래퍼** |
| **결과물 형태** | **데스크톱 CLI 실행 파일(`es0-file-transfer.exe`) + AI 에이전트 스킬 패키지([`skill/SKILL.md`](skill/SKILL.md))** |
| **사용 모델명 / 교체 가능여부** | **특정 LLM 비종속 (100% 교체 가능)**<br>• **폐쇄망(업무망) / 행안부 AI 공통기반 모델**: EXAONE, Gemma, Llama, Solar, HyperCLOVA X, GPT-OSS 등 OpenAI 호환 API 모델 (`opencode` 연동)<br>• **인터넷망 상용 모델**: Gemini, Claude, GPT 시리즈 등 (`Antigravity`, `Claude Code`, `opencode` 연동)<br>※ 자연어 해석(LLM)과 레거시 UI 제어(CLI 래퍼)를 완전 분리하여 코드 수정 없이 설정 파일 변경만으로 즉시 모델 교체 가능 |
| **공공 GitLab 프로젝트 링크** | [`https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer`](https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer) |

### 나. 문제 인식과 해결 접근 : "공공 AI 자동화의 마지막 1마일(Last-Mile) 단절 해소"

공공기관 망분리 환경(인터넷망 ↔ 업무망)에서는 AI 에이전트가 자료 조사·데이터 분석·보고서 작성을 마쳐도, 반대편 망으로 파일을 옮기려면 매번 사람이 수작업으로 망간자료전송 SW(휴네시온 i-oneNet / `FTC_Client_Main.exe`)에 로그인해 첨부·사유입력·승인확인·수신함 다운로드를 반복해야 하는 **'공공 AI 자동화의 마지막 1마일 단절'**이 발생합니다.

`es0-file-transfer`는 사람의 개입이나 화면 포커스 방해 없이 AI 에이전트가 자연어 지시 한 줄로 인터넷망과 업무망 간 파일·클립보드를 안전하게 송수신할 수 있도록 구현한 **Agent-First 기반 망간자료전송 무인 자동화 CLI 래퍼 및 에이전트 스킬**입니다.

### 다. 6대 주요 기능

1. **다중 파일·폴더 '내게 보내기' 자동 송신 및 결재 검증 (`send`)**: 파일·폴더 경로를 검증(원본 읽기 전용 보호 및 SHA-256 해시 산출)한 뒤, 고유 식별자(`TX_ID`)와 1줄 사유를 자동 주입하여 송신하고 '보낸 파일함'에서 결재 상태(`approved`/`pending`/`rejected`)까지 실시간 판정합니다.
2. **자연어 조건 기반 스마트 선별 수신 (`receive`)**: 사용자의 자연어(*"오늘 13시쯤 받은 기상 CSV 받아줘"*)를 에이전트가 ISO 8601 시각(`--since`, `--until`), 파일명 정규식(`--name-regex`), 제목(`--title-contains`)으로 변환하여 대상 첨부파일만 고속 선별 다운로드 및 중복 파일 충돌 방지(`--on-conflict suffix`) 처리합니다.
3. **망간 클립보드 텍스트 즉시 전송 (`clipboard`)**: 별도 문서 파일 생성 없이 에이전트가 요약한 텍스트나 메모 파일(`--text`, `--text-file`)을 UTF-16 유니코드 클립보드(`CF_UNICODETEXT`)로 주입하여 반대편 망으로 즉시 전송합니다.
4. **인터넷망·업무망 통합 프로필 (`UiProfile`) 지원**: 단일 실행 파일(`es0-file-transfer.exe`) 내에 `internet`과 `intranet` UI 프로필을 내장하여 양쪽 망의 화면·컨트롤 차이를 설정 하나로 완벽히 흡수합니다.
5. **원클릭 오프라인 설치 및 3대 에이전트 무인 권한 등록 (`setup` / `install.bat`)**: 파이썬이 없거나 외부 인터넷이 차단된 업무망에서도 즉시 구동되며, `Antigravity`·`Claude Code`·`opencode`에 스킬 복사 및 무승인 실행 권한을 멱등(Idempotent)하게 자동 등록합니다.
6. **환경설정·이력 감사·자가진단 및 계약 검증 (`settings` / `history` / `doctor` / `schema`)**: 세션 유지시간 연장(최대 999분), 송신 결재 이력 조회, UI 트리 덤프 진단, 비밀번호 원천 마스킹 및 JSONL 감사 로그 기록, 가짜 드라이버(`FakeFtcDriver`) 기반 65종 오프라인 자동화 테스트를 제공합니다.

---

## 2. 상세 설계 내역 (Architecture & Engineering Specs)

### 2.1 7대 Agent-First 설계 원칙

모든 모듈은 에이전트 호출 안정성과 보안성을 보장하기 위해 다음 7대 원칙([`docs/design/01-requirements.md`](docs/design/01-requirements.md))을 엄격히 준수합니다.

| ID | 원칙 | 설계 및 구현 내역 |
| :---: | :--- | :--- |
| **P1** | **엄격한 입력** | 래퍼 내부 자연어 파싱 코드 금지. 시각은 ISO 8601(`YYYY-MM-DD`, `YYYY-MM-DDTHH:MM[:SS]`), 파일 선별은 정규식(`--name-regex`)·해시 ID(`^[0-9a-f]{12}$`)만 수용. 제어문자(`U+0000~U+001F`), 깨진 인코딩(`U+FFFD`), 와일드카드(`*`, `?`), 짝 안 맞는 따옴표는 UI 실행 전 즉시 거부(`E_INPUT`, 종료코드 2) |
| **P2** | **비대화형** | `input()`이나 대화형 프롬프트 일체 배제. 모든 동작은 CLI 인자·환경변수·`config.ini`로만 제어하며 타임아웃 내에 반드시 종료 |
| **P3** | **구조화 출력** | 정상 결과는 `stdout`에 단일 JSON 봉투 1개만 출력, 오류는 `stderr`에 단일 JSON 오류 봉투(`code`, `message`, `hint`, `retryable`) + 비정상 종료코드(1~10) 반환 |
| **P4** | **출력량 제어** | 에이전트 컨텍스트 오염 방지를 위해 `--limit`, `--fields a,b,c` 필드 프로젝션 및 기본 상한(`--max 20`) 적용 |
| **P5** | **파괴적 작업 보호** | 상태를 변경하는 모든 명령(`send`, `receive`, `clipboard`, `settings set`, `setup`)에 `--dry-run` 지원. 다운로드 허용 횟수(예: 3회) 소진을 막기 위해 무필터 호출 시 `download_count == 0` 파일만 수신 |
| **P6** | **근거·추적 및 보안** | 입출력 파일 크기 및 `SHA-256` 무결성 해시 산출, 전 실행 이력을 `%LOCALAPPDATA%\ES0\es0-file-transfer\logs\YYYY-MM.jsonl`에 기록(비밀번호·클립보드 원문 마스킹). 망간SW 유래 문자열은 프롬프트 인젝션 방지를 위해 정화 후 데이터로만 취급 |
| **P7** | **명세 우선** | `core/models.py`의 Pydantic v2 모델을 단일 원천(SSOT)으로 삼아 `es0-file-transfer schema [COMMAND]`로 실시간 JSON Schema 제공 |

---

### 2.2 3-Tier 개념도 및 6계층 클린 아키텍처

#### 가. 3-Tier 역할 분리 개념도 (인간 - 에이전트 - 래퍼)

```mermaid
flowchart LR
    Human((인간 사용자)) -- "자연어 지시\n('13시쯤 온 기상 CSV 받아줘')" --> Agent{"AI 에이전트\n(opencode / Antigravity / Claude)"}
    subgraph Wrapper ["래퍼 (es0-file-transfer.exe)"]
        direction TB
        Gate["CLI 창구 (cli / services / core)"]
        Legacy[("망간SW (FTC_Client_Main.exe)")]
        Gate -- "비활성 UIA / Win32 제어" --> Legacy
        Legacy -. "그리드·상태·팝업 반환" .-> Gate
    end
    Agent -- "구조화 인자\n(--since 2026-10-12T12:50 --name-regex ...)" --> Gate
    Gate -- "단일 JSON 봉투 (stdout/stderr) + 종료코드" --> Agent
```

- **역할 경계**: 자연어 해석은 오직 에이전트(LLM)만 수행하고, 레거시 GUI 조작은 오직 래퍼(`es0-file-transfer.exe`)만 수행합니다.

#### 나. 6계층 의존성 아키텍처 (`cli → services → core / ports / adapters / infra`)

```mermaid
flowchart TB
    CLI["cli 계층\n인자 파싱(argparse), JSON 봉투 직렬화(envelope.py), 종료코드 매핑"]
    SVC["services 계층\n명령별 유스케이스 오케스트레이션 (send, receive, clipboard, settings, history, doctor, setup)"]
    CORE["core 계층 (Pure Domain)\nPydantic 모델(models.py), 입력 검증(validate.py), 선별 정책(selection.py),\n결재 매핑(approval.py), TX_ID/충돌 파일명(naming.py), 해시 ID(ids.py), 오류코드(errors.py)"]
    PORT["ports 계층\nFtcDriver Protocol 인터페이스 (driver.py)"]
    UIA["adapters.uia 계층\nUiaFtcDriver, 세션 상태기계(session.py), Win32 메시지(win32.py),\n화면별 제어(screens/*), 망별 프로필(profiles/internet.py, intranet.py)"]
    FAKE["adapters.fake 계층\nFakeFtcDriver (망간SW 미설치 PC 시뮬레이션·계약 테스트용)"]
    INFRA["infra 계층\n설정 병합(config.py), 경로(paths.py), JSONL 감사로그(audit_log.py),\n단일 실행 뮤텍스(lock.py), 파일 안정화·이동·해시(relocate.py), 하네스 설치기(harness/*)"]

    CLI --> SVC
    SVC --> CORE
    SVC --> PORT
    SVC --> INFRA
    UIA -. 구현 .-> PORT
    FAKE -. 구현 .-> PORT
```

- **계층 격리 규칙**: `core` 계층은 `pywinauto`·`pywin32` 등 OS 종속 라이브러리를 일체 import하지 않는 순수 도메인 계층이며, `ports/driver.py`의 `FtcDriver` 프로토콜을 통해 실측 드라이버(`UiaFtcDriver`)와 시뮬레이션 드라이버(`FakeFtcDriver`)를 완벽히 교체할 수 있습니다.

#### 다. 디렉터리 및 모듈 배치 구조

```text
es0-file-transfer/
├── install.bat / install.ps1        # 원클릭 오프라인/온라인 가상환경(.venv) 구축 및 스킬 자동 등록 스크립트
├── pyproject.toml                   # 프로젝트 메타데이터 및 단일 버전 원천(SSOT)
├── config.ini.template              # 외부 격리 설정 파일 템플릿
├── mock_data/                       # 심사·시연용 모의 데이터 3종 (개인정보 0건)
│   ├── weather_20261012_1300.csv    # 기상 관측 통계 모의 데이터 (CSV)
│   ├── daily_analysis_report.pdf    # 일일 기상·재난 분석 요약 보고서 (PDF)
│   └── handover_summary_memo.txt    # 클립보드 전송용 업무 인계 요약 메모 (TXT)
├── skill/                           # 에이전트 탑재용 스킬 패키지
│   ├── SKILL.md                     # 에이전트 행동 수칙 및 1-Shot 호출 지침
│   └── references/cli.md            # CLI 상세 계약 레퍼런스
├── src/es0_file_transfer/
│   ├── __main__.py                  # 패키지 실행 진입점
│   ├── cli/                         # main.py, envelope.py, commands/{send,receive,clipboard,settings,history,doctor,setup,schema,version}.py
│   ├── services/                    # 명령별 비즈니스 유스케이스 서비스
│   ├── core/                        # models.py, errors.py, validate.py, selection.py, naming.py, approval.py, ids.py
│   ├── ports/driver.py              # FtcDriver Protocol 정의
│   ├── adapters/
│   │   ├── uia/                     # driver.py, session.py, win32.py, screens/*, profiles/{base,internet,intranet}.py
│   │   └── fake/driver.py           # FakeFtcDriver (시나리오 주입형 테스트 드라이버)
│   └── infra/                       # config.py, paths.py, audit_log.py, lock.py, relocate.py, harness/{antigravity,claude,opencode}.py
├── tests/
│   ├── unit/                        # 도메인·검증·프로필·팝업·문서 단위 테스트
│   ├── contract/                    # FakeFtcDriver 기반 전 명령 CLI 계약·회귀 테스트
│   └── live/                        # 실제 망간SW 연동 실측 테스트 (-m live)
├── scripts/
│   ├── build.py                     # PyInstaller --onedir 단독 실행 파일 빌드 스크립트
│   └── release.py                   # 오프라인 휠 수집 및 배포용 아카이브 패키징 스크립트
└── docs/design/                     # 00-index.md ~ 12-decisions.md 상세 설계 문서 13종
```

---

### 2.3 데이터 흐름도(DFD) 및 송수신 처리 파이프라인

#### 가. 전체 데이터 흐름도 (DFD Level 0)

```mermaid
flowchart LR
    Agent["AI 에이전트"]
    W(("es0-file-transfer\n래퍼"))
    FTC["망간SW\n(FTC_Client_Main.exe)"]
    SRV["망간 중계 서버"]
    SRC[("송신 원본 파일\n(읽기 전용)")]
    DL[("망간SW 기본 다운로드 폴더")]
    DEST[("수신 목적지 (--dest)")]
    CFG[("config.ini\n(%LOCALAPPDATA%)")]
    LOG[("감사 로그 JSONL\n(비밀번호 마스킹)")]
    CLIP[("OS 클립보드\n(CF_UNICODETEXT)")]

    Agent -- "구조화 CLI 인자" --> W
    W -- "JSON 봉투 (stdout/stderr)" --> Agent
    CFG -- "계정·프로필·타임아웃" --> W
    W -- "실행 감사 기록" --> LOG
    SRC -- "경로 검증 + 크기·SHA-256" --> W
    W -- "절대경로·TX_ID·사유 주입" --> FTC
    W -- "유니코드 텍스트 주입" --> CLIP
    CLIP --> FTC
    FTC <-->|"반출·반입 전송"| SRV
    FTC -- "첨부 내려받기" --> DL
    DL -- "안정화 감지·해시 산출" --> W
    W -- "--dest 지정 시 안전 이동" --> DEST
```

#### 나. 송신(`send`) 데이터 처리 흐름

```mermaid
flowchart LR
    P["입력 경로 목록"] --> V["사전 검증\n(존재·제어문자·와일드카드)"]
    V --> E["폴더 재귀 전개 → 파일 목록"]
    E --> H["원본 크기 + SHA-256 해시 계산"]
    E --> T["TX_ID 제목 + 1줄 사유 생성"]
    T --> U["망간SW 내게 보내기 팝업:\n제목·내용·파일 경로 주입"]
    E --> U
    U --> G["첨부 그리드 행 수 대조\n(불일치 시 E_ATTACH_MISMATCH)"]
    G --> S["전송 실행 및 팝업 승인"]
    S --> R["보낸 파일함 조회:\nTX_ID 행 결재 상태 판정"]
    R --> O["stdout JSON 반환\n(tx_id, files, verification)"]
    H --> O
```

#### 다. 수신(`receive`) 데이터 처리 흐름 및 선별 정책

```mermaid
flowchart TB
    I["인자: --dest(선택), 필터, --max"] --> G["망간SW 다운로드 폴더 확인\n(캐시 우선 조회)"]
    G --> L["받은 파일함 그리드 행 요약 스캔\n(제목·시각 사전 필터링으로 불필요한 클릭 생략)"]
    L --> K["일치 게시물 클릭 → 첨부 메타 로드\npost_id / file_id 해시 계산"]
    K --> SEL["선별 정책 적용 (core/selection.py):\n필터·다운로드 횟수·한도·--max"]
    SEL -->|"--dry-run"| OUT1["stdout JSON: planned 후보 목록"]
    SEL --> SNAP["다운로드 폴더 스냅샷"]
    SNAP --> D["첨부별 다운로드 실행 + 완료 팝업 자동 정리"]
    D --> W8["새 파일 감지 + 크기 안정화 대기"]
    W8 --> MV["--dest 지정 시 이동 (미지정/동일 시 제자리 유지)"]
    MV --> HS["최종 크기 + SHA-256 산출"]
    HS --> OUT2["stdout JSON: items[] 판정·경로·해시"]
```

| 구분 | 수신 선별 규칙 (`core/selection.py`) |
| :--- | :--- |
| **필터 미지정 호출** | 아직 한 번도 받지 않은 첨부(`download_count == 0`)만 다운로드 대상으로 선별 (실수로 다운로드 횟수를 소진하는 사고 방지) |
| **필터 지정 호출** | `--since`, `--until`, `--name-regex`, `--title-contains`, `--id` 중 1개 이상 지정 시, 모든 지정 조건을 AND로 만족하는 첨부를 다운로드 횟수와 무관하게 선별 |
| **한도 도달 보호** | `download_count >= download_limit`(예: `3/3`)인 첨부는 무조건 건너뛰고 `reason: "limit_reached"` 기록 |
| **상한 제어 (`--max`)** | 선별된 첨부가 `--max`(기본 20, 최대 100)를 초과하면 최신순으로 자르고 나머지는 `reason: "max_exceeded"`로 건너뜀 |
| **제자리 유지 최적화** | `--dest`를 생략하거나 망간SW 기본 다운로드 폴더와 동일하면 불필요한 파일 이동을 생략하고 제자리에서 즉시 SHA-256 해시를 산출 |

---

### 2.4 제어 흐름, 세션 상태기계 및 포커스 비탈취 백그라운드 제어

#### 가. 세션 상태기계 (`adapters/uia/session.py`)

```mermaid
stateDiagram-v2
    [*] --> Probe
    Probe --> NotRunning: 프로세스 없음
    Probe --> Hung: 창 응답 없음 (5초 이상)
    Probe --> LoginWindow: FrmLogin 감지
    Probe --> MainReady: FrmFtcClientMain 감지
    Hung --> NotRunning: kill_hung_instance=true 시 강제 종료 후 재기동
    Hung --> [*]: kill_hung_instance=false 시 E_LEGACY_HUNG (종료 4)
    NotRunning --> Starting: 비활성 최소화(SW_SHOWMINNOACTIVE) 기동
    Starting --> LoginWindow: 30초 이내 로그인 창 출현
    Starting --> [*]: 시간초과 E_LEGACY_LAUNCH (종료 4)
    LoginWindow --> LoggingIn: ID/PW 비활성 주입 및 로그인 클릭
    LoggingIn --> MainReady: 메인 창 출현
    LoggingIn --> [*]: 인증 실패 팝업 또는 시간초과 E_AUTH (종료 5)
    MainReady --> Ready: 잔여 모달 팝업 정리 및 창 모드 적용
    Ready --> [*]
```

#### 나. 포커스 비탈취(Non-Intrusive) 백그라운드 제어 및 1-Shot 고속 최적화

1. **화면 포커스 탈취 원천 금지 (`SetForegroundWindow`, `SW_HIDE` 미사용)**:
   - 자동화 도중 사용자가 작성 중인 공문서·브라우저 포커스를 빼앗지 않도록 `SW_SHOWMINNOACTIVE` 및 비활성 창 제어 방식을 사용합니다.
   - 버튼 클릭과 텍스트 입력은 마우스 커서를 이동시키지 않고 Win32 `PostMessage`(`BM_CLICK`, `WM_LBUTTONDOWN`/`UP`), `WM_SETTEXT`, UIA `ValuePattern`/`InvokePattern`으로 직접 전달합니다.
2. **1-Shot 고속 처리 최적화**:
   - **받은 파일함 사전 필터링**: 모든 게시물 행을 일일이 클릭해 하단 상세 패널(`UcPackFileInfo`)을 로드하지 않고, 상단 그리드 행의 제목·보낸날짜 셀을 먼저 읽어 `--since`/`--until`/`--title-contains` 조건에 부합하는 행만 클릭합니다.
   - **조기 종료(Early-Exit) 고속 폴링**: 고정 `sleep` 대신 0.1~0.2초 주기의 조건부 폴링을 적용하여 UI 전환 및 파일 다운로드 완료 즉시 다음 단계로 진입합니다.
   - **다중 첨부파일 안정 수신 및 잔여 팝업 정리**:同一 게시물 내 다중 첨부파일 다운로드 시 부모 게시물 행 재선택 검증을 수행하며, 작업 종료 시 `driver.cleanup()`이 남아 있는 완료 알림창(`파일 다운로드 완료`)을 자동 정리합니다.

---

### 2.5 인터넷망·업무망 듀얼 프로필(`UiProfile`) 및 실측 UI 식별자 설계

단일 실행 파일(`es0-file-transfer.exe`) 안에 인터넷망(`internet`)과 업무망(`intranet`) 프로필(`src/es0_file_transfer/adapters/uia/profiles/`)을 모두 내장하여 양쪽 망의 UI 차이를 코드 수정 없이 처리합니다([`docs/legacy/ui-diff-intranet.md`](docs/legacy/ui-diff-intranet.md)).

| 구분 | 인터넷망 프로필 (`internet`) | 업무망 프로필 (`intranet`) | 설계 처리 방식 |
| :--- | :--- | :--- | :--- |
| **대상 실행 파일** | `FTC_Client_Main.exe` | `FTC_Client_Main.exe` | `.NET WinForms + DevExpress 14.2` 동일 아키텍처 |
| **로그인 창 제목 (`login_title_re`)** | `인터넷망 로그인` | `(업무망\|망간\s*자료전송)\s*로그인` | 정규식 매칭으로 기관별 타이틀 변형 흡수 |
| **메인 창 제목 (`main_title_re`)** | `.+ 님의 인터넷망 자료전송` | `.+ 님의 업무망 자료전송` | 사용자명과 무관하게 패턴 매칭 (메인 창 강제 닫힘 방지) |
| **사유 입력 필수 여부 (`desc_required`)** | `False` | `True` (업무망→인터넷망 반출 시 필수) | `--desc` 미지정 시 `첨부파일(N개): 파일명...` 자동 생성·주입 |
| **대상 망 체크박스 (`AutomationId`)** | `chkNetwork_01` (`업무망`) | `chkNetwork_01` (`인터넷망`, 기본 체크) | 미체크 상태일 때만 체크박스 토글 수행 |
| **파일 대화상자 (`#32770`) 경로 Edit** | 1~2단계 `Edit(cid=1148)` | `ComboBoxEx32 > ComboBox > Edit(cid=1148)` 3단계 중첩 | 재귀 탐색(`find_deep_edit`)으로 중첩 깊이에 무관하게 경로 주입 |
| **모달 팝업 Win32 클래스** | `WindowsForms10.Window.8.app...` | `WindowsForms10.Window.8.app...` | 범용 WinForms 클래스 스킵 금지 + 라벨(`STATIC`) 오클릭 방지 및 진행 중(`취소` 버튼) 팝업 보호 |

---

### 2.6 CLI 입출력 계약(JSON Envelope) 및 오류·종료코드 명세

#### 가. 표준 JSON 출력 봉투 (`cli/envelope.py`)

- **성공 시 (`stdout`, 종료코드 `0`)**:
  ```json
  {
    "ok": true,
    "command": "send",
    "data": {
      "tx_id": "기상관측 자료 반입 - 2026-10-12 14:05:33",
      "description": "일일 기상관측 통계 및 분석 보고서",
      "files": [
        {
          "path": "D:\\es0-file-transfer\\mock_data\\weather_20261012_1300.csv",
          "size": 524,
          "sha256": "..."
        }
      ],
      "count": 1,
      "verification": {
        "performed": true,
        "status": "approved",
        "approval_state": "결재 예외",
        "matched_title": "[반출] 기상관측 자료 반입 - 2026-10-12 14:05:33"
      }
    },
    "warnings": [],
    "meta": {
      "version": "X.Y.Z",
      "profile": "internet",
      "run_id": "r-7f3a1b2c",
      "started_at": "2026-10-12T14:05:30+09:00",
      "duration_ms": 4820,
      "dry_run": false
    }
  }
  ```

- **오류 시 (`stderr`, 종료코드 `1~10`)**:
  ```json
  {
    "ok": false,
    "command": "receive",
    "error": {
      "code": "E_UI_TIMEOUT",
      "message": "받은 파일함 그리드를 지정된 시간 내에 찾지 못했습니다.",
      "hint": "1회 재시도하십시오. 반복되면 es0-file-transfer doctor --dump-ui ui_tree.json 실행 후 점검하십시오.",
      "retryable": true,
      "retry_after_sec": 5,
      "details": { "screen": "main", "selector": "packListGridControl" }
    },
    "meta": { "version": "X.Y.Z", "profile": "intranet", "run_id": "r-9c4d2e1f", "dry_run": false }
  }
  ```

#### 나. 종료코드 ↔ 오류코드 매핑표 (`core/errors.py`)

| 종료코드 | 오류코드 | 의미 | 재시도 가능 (`retryable`) |
| :---: | :--- | :--- | :---: |
| **0** | — | 명령 정상 완료 | — |
| **1** | `E_INTERNAL` | 예상하지 못한 내부 예외 | 아니오 |
| **2** | `E_INPUT` | 인자 형식·값 오류, 존재하지 않는 경로, 제어문자/와일드카드 포함 | 아니오 |
| **3** | `E_CONFIG` | `config.ini` 누락, 필수 설정값 오류, 망간SW 실행 파일 미존재 | 아니오 |
| **4** | `E_LEGACY_LAUNCH` / `E_LEGACY_HUNG` | 망간SW 기동 실패 또는 창 응답 없음(Hung) | 예 |
| **5** | `E_AUTH` | 로그인 실패 (계정 정보 불일치 또는 인증 팝업 발생) | 아니오 |
| **6** | `E_UI_TIMEOUT` / `E_UI_NOT_FOUND` / `E_UI_UNEXPECTED_POPUP` | UI 컨트롤 탐색 시간 초과 또는 정의되지 않은 모달 팝업 출현 | 예 (1회) |
| **7** | `E_VERIFY_REJECTED` / `E_LEGACY_REJECTED` / `E_ATTACH_MISMATCH` | 결재 반려, 망간 보안정책 차단 팝업(실행파일 등), 첨부 개수 불일치 | 아니오 |
| **8** | `E_PARTIAL` | 다중 첨부 수신 중 일부 항목만 성공 (실패 항목만 재시도 가능) | 실패 항목만 |
| **9** | `E_BUSY` | 다른 `es0-file-transfer` 프로세스가 실행 중 (`Local\ES0_FILE_TRANSFER` 뮤텍스) | 예 |
| **10** | `E_FS` | 파일 이동·생성·권한 오류 | 상황별 |

---

## 3. 구동 안내서 (심사위원 및 사용자 실행 가이드)

### 3.1 실행 환경

#### 가. 운영체제(OS) 및 하드웨어 권장 사양
- **운영체제**: Windows 10 (64-bit, 21H2 이상) 또는 Windows 11 (64-bit)
  - *기술적 사유*: Windows UI Automation(UIA) 컨트롤 트리 제어 및 Win32 API(`PostMessage`, `WM_SETTEXT`, `CF_UNICODETEXT`, Named Mutex) 기반 비활성 창 제어 사용
- **권장 사양**: CPU 4코어 이상, RAM 8GB 이상, 디스크 여유 공간 500MB 이상
- **네트워크 환경**: 공공기관 망분리 환경(**인터넷망 PC** 및 **업무망 PC** 양쪽 모두 동일 패키지로 동작) 및 일반 단독 Windows PC(사전 검증 `--dry-run` 및 65종 시뮬레이션 계약 테스트 구동 가능)

#### 나. 필요 소프트웨어 및 실행 구성
1. **단독 바이너리 실행 환경 (파이썬 무설치 PC — 즉시 구동 권장)**
   - **필수 추가 소프트웨어**: **없음**
   - 릴리스 패키지의 `dist/es0-file-transfer.exe` 및 `dist/_internal/` 런타임 번들(`PyInstaller --onedir` 빌드)에 Python 3.12 인터프리터와 필수 라이브러리가 모두 내장되어 있어 별도 설치 없이 즉시 실행됩니다.
2. **오프라인/온라인 개발·테스트 환경 (소스코드 직접 수정 및 65종 테스트 구동 시)**
   - **Python**: Python 3.12 (`python-3.12.x-amd64` 권장)
   - **오프라인 휠 패키지(`wheels/`) 지원**: 올인원 릴리스 패키지(`es0-file-transfer-win64-all-in-one.zip`)에는 외부 인터넷이 차단된 업무망에서도 네트워크 연결 없이 가상환경(`.venv`)과 패키지를 100% 설치할 수 있도록 `pydantic`, `pywinauto`, `pywin32`, `pytest`, `ruff`, `mypy` 등 32종의 `.whl` 파일이 동봉되어 있습니다. (Git 저장소를 직접 클론한 경우에는 `install.ps1`이 자동으로 온라인 PyPI 설치로 폴백합니다.)
3. **대상 레거시 소프트웨어 (실제 망간 자료전송 시연 시)**
   - 휴네시온(Hunesion) i-oneNet 자료교환클라이언트 (`C:\자료교환클라이언트\FTC_Client_Main.exe`, .NET WinForms + DevExpress 14.2 기반)
   - **심사위원 구동 편의 지원 (망간SW 미설치 PC 대응)**: 심사위원 PC에 기관용 망간SW가 설치되어 있지 않더라도, **① `--dry-run` 실행 계획 검증 모드**, **② `version` / `schema` / `doctor` 명세·진단 명령**, **③ 가짜 드라이버(`FakeFtcDriver`) 기반 65종 단위·계약 테스트(`pytest -m "not live"`)**를 통해 전 기능의 비즈니스 로직과 입출력 JSON 계약을 100% 로컬에서 구동·검증할 수 있습니다.
4. **연동 AI 에이전트 하네스 (선택)**
   - **opencode** (업무망 폐쇄형 환경 및 행안부 공통기반/로컬 LLM 연동 시 권장)
   - **Antigravity** 또는 **Claude Code** (인터넷망 환경 권장)

---

### 3.2 설치·실행 절차 (단계 1 ~ 단계 4)

#### 단계 1: 산출물 패키지 확보 및 압축 해제
1. 공공 GitLab [최신 릴리스 페이지](https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer/-/releases/permalink/latest)에서 **`es0-file-transfer-win64-all-in-one.zip`**을 내려받아 로컬 폴더(예: `D:\es0-file-transfer`)에 압축을 해제하거나, Git 저장소를 클론합니다:
   ```powershell
   git clone https://gitlab.aigov.go.kr/darkagebut/es0-file-transfer.git D:\es0-file-transfer
   cd D:\es0-file-transfer
   ```
2. 주요 디렉터리 구성을 확인합니다:
   - `install.bat` / `install.ps1` : 원클릭 가상환경(`.venv`) 구축, `PATH` 등록, 에이전트 스킬 자동 설치 스크립트
   - `dist/es0-file-transfer.exe` : 파이썬 무설치 단독 실행 파일 (올인원/단독 실행 릴리스 패키지에 포함, 또는 `uv run python scripts/build.py`로 즉시 빌드 가능)
   - `mock_data/` : 시연 및 테스트용 모의 데이터 3종 (`weather_20261012_1300.csv`, `daily_analysis_report.pdf`, `handover_summary_memo.txt`)
   - `src/es0_file_transfer/` : 원본 Python 소스코드 (`cli`, `services`, `core`, `ports`, `adapters`, `infra`)
   - `skill/` : AI 에이전트 탑재용 스킬 명세서(`SKILL.md`) 및 CLI 계약 참조 문서(`references/cli.md`)
   - `tests/` : 단위 테스트(`tests/unit/`) 및 가짜 드라이버 계약 테스트(`tests/contract/`) 총 65종
   - `wheels/` : 오프라인 설치용 Python 3.12 `.whl` 패키지 32종 (올인원 릴리스 패키지에 포함)

#### 단계 2: 원클릭 자동 설치 (`install.bat` 실행)
1. 탐색기에서 **`install.bat`을 더블클릭**하거나, PowerShell 터미널에서 아래 명령을 실행합니다:
   ```powershell
   cd D:\es0-file-transfer
   .\install.bat
   ```
   *(참고: Python이 설치되지 않은 PC에서는 이 단계를 건너뛰고 `dist\es0-file-transfer.exe`를 바로 실행할 수 있습니다.)*
2. `install.bat`(`install.ps1`)이 다음 **6단계 설치 과정**을 자동으로 완료합니다:
   - `[1/6]` PC 내 Python 3.12 실행 파일 탐색 (`%LOCALAPPDATA%`, `C:\Python312`, `uv` Python, `py -3.12` 등 자동 감지)
   - `[2/6]` 로컬 가상환경(`.venv`) 생성
   - `[3/6]` `wheels/` 폴더가 있으면 외부 인터넷 없이 오프라인 일괄 설치(`--no-index --find-links`), 없으면 온라인 PyPI로 Editable 소스(`pip install -e .`) 및 테스트 도구 설치
   - `[4/6]` Windows 사용자 `PATH` 환경변수 최상단에 CLI 실행 경로(`.venv\Scripts`) 등록 및 루트 래퍼(`es0-file-transfer.cmd`) 생성
   - `[5/6]` `%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini` 설정 파일 생성 및 에이전트 스킬 등록(`setup config` & `setup install`)
   - `[6/6]` 65종 오프라인 단위·계약 테스트(`pytest -m "not live"`) 및 시스템 자가진단(`es0-file-transfer doctor`) 자동 실행

#### 단계 3: 망별 프로필 지정 및 계정 설정 (`config.ini`)
1. 사용 환경(인터넷망 또는 업무망)에 맞춰 설정 파일과 에이전트 하네스 스킬을 등록합니다:
   ```powershell
   # 인터넷망 PC 설정 및 전체 에이전트(Antigravity, Claude Code, opencode) 스킬 등록
   es0-file-transfer setup config --auto-detect --profile internet
   es0-file-transfer setup install --target all

   # 업무망 PC 설정 및 opencode 스킬 등록
   es0-file-transfer setup config --auto-detect --profile intranet
   es0-file-transfer setup install --target opencode
   ```
2. 실제 망간SW 자동 로그인을 사용할 경우, `%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini` 파일을 메모장으로 열어 `[ftc]` 섹션의 `user_id`와 `user_pw`를 입력하고 저장합니다.
   - **보안 설계**: 설정 파일은 에이전트 스킬 폴더 외부(`%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini`)에 격리 저장되어 버전 업그레이드나 Git 작업 시에도 노출·초기화되지 않으며, 에이전트는 비밀번호를 묻거나 열람하지 않습니다.

#### 단계 4: 심사위원 즉시 구동 확인 명령 (4종)
PowerShell에서 아래 명령을 순서대로 실행하여 정상 설치 및 계약 동작을 즉시 확인합니다(단독 바이너리 사용 시 `es0-file-transfer` 대신 `.\dist\es0-file-transfer.exe` 입력):
```powershell
# 1. 버전 및 빌드 메타데이터 JSON 출력 확인
es0-file-transfer version

# 2. 전체 명령어 입출력 JSON Schema 명세 출력 확인
es0-file-transfer schema

# 3. 환경설정·망간SW 경로·에이전트 권한 등록 상태 자가진단
es0-file-transfer doctor

# 4. 가짜 드라이버(FakeFtcDriver) 기반 65종 전체 시나리오 자동 검증 (망간SW 미설치 PC에서도 100% 통과)
.\.venv\Scripts\pytest.exe -m "not live" -v
```

---

### 3.3 LLM 연결 설정 (행안부 AI 공통기반 모델 연동 및 교체)

#### 가. LLM 완전 비종속(Model-Agnostic) 연결 구조
`es0-file-transfer`는 **자연어 이해(AI 에이전트/LLM)**와 **레거시 GUI 조작(`es0-file-transfer.exe`)**을 표준 마크다운 스킬 명세([`skill/SKILL.md`](skill/SKILL.md))와 입출력 JSON 봉투(`stdout`/`stderr`)로 완전 분리하였습니다.
- 래퍼 내부에는 특정 LLM SDK나 API 호출 코드가 전혀 없습니다. 어떤 LLM이든 에이전트 하네스(`opencode`, `Antigravity`, `Claude Code`)에 연결되어 `SKILL.md`를 읽고 표준 CLI 명령을 호출하기만 하면 동일하게 작동합니다.

#### 나. 행정안전부 AI 공통기반 지원 모델 연결 및 교체 방법 (`opencode` 기준)
폐쇄망(업무망) 또는 기관 자체 서버에서 **행정안전부 AI 공통기반 지원 모델(EXAONE, Gemma, Llama, Solar, HyperCLOVA X, GPT-OSS)**을 연결할 때는 업무망 에이전트인 **`opencode`**의 설정 파일에서 엔드포인트와 모델을 지정합니다.

- **설정 파일 및 키 입력 위치**: `%USERPROFILE%\.config\opencode\opencode.json`
- **공통기반 지원 모델 연결 및 교체 설정 예시 (`opencode.json`)**:
  ```json
  {
    "$schema": "https://opencode.ai/config.json",
    "provider": {
      "gov-ai-common": {
        "npm": "@ai-sdk/openai-compatible",
        "name": "행정안전부 AI 공통기반 / 기관 내부 LLM 서버 (vLLM·Ollama)",
        "options": {
          "baseURL": "http://10.x.x.x:8000/v1",
          "apiKey": "여기에_API_KEY_입력_또는_내부망_무인증시_EMPTY"
        },
        "models": {
          "exaone-4.0-32b": { "name": "LG EXAONE 4.0 32B" },
          "gemma-3-27b": { "name": "Google Gemma 3 27B" },
          "llama-3.3-70b": { "name": "Meta Llama 3.3 70B" },
          "solar-pro2": { "name": "Upstage Solar Pro 2" },
          "hcx-dash-002": { "name": "NAVER HyperCLOVA X" },
          "gpt-oss-120b": { "name": "GPT-OSS 120B" }
        }
      }
    },
    "model": "gov-ai-common/exaone-4.0-32b",
    "permission": {
      "bash": {
        "*es0-file-transfer*": "allow"
      }
    }
  }
  ```
- **모델 교체 방법**:
  1. `opencode.json`의 `"model"` 값을 `"gov-ai-common/gemma-3-27b"`, `"gov-ai-common/llama-3.3-70b"`, `"gov-ai-common/solar-pro2"` 등으로 변경하거나, `opencode` 실행 화면에서 `/models` 명령어로 즉시 모델을 전환합니다.
  2. 로컬 PC에서 Ollama로 직접 구동 시에는 `"baseURL": "http://127.0.0.1:11434/v1"`로 설정하고 `ollama pull gemma3` 또는 `ollama pull exaone3.5`만 수행하면 외부 API 키 없이도 완전 오프라인 구동이 가능합니다.

#### 다. 인터넷망 에이전트 하네스 모델 연결·교체 및 자동 권한 등록 규격
`es0-file-transfer setup install --target all` 실행 시 아래 3대 에이전트 하네스에 스킬 문서 복사 및 무승인 실행 권한이 자동으로 병합(원본은 `*.es0bak-YYYYMMDDHHMMSS`로 자동 백업)됩니다.

| 하네스 | 스킬 설치 경로 | 권한 설정 파일 및 자동 등록 규칙 | 모델 교체 방법 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `%USERPROFILE%\.gemini\config\skills\es0-file-transfer\` | `%USERPROFILE%\.gemini\config\config.json`<br>`userSettings.globalPermissionGrants.allow`에 `command(<exe 경로>)` 등록 | 상단 Model Selection에서 Gemini, Claude 등 즉시 변경 |
| **Claude Code** | `%USERPROFILE%\.claude\skills\es0-file-transfer\` | `%USERPROFILE%\.claude\settings.json`<br>`permissions.allow`에 `Bash(<exe 경로>:*)`, `PowerShell(<exe 경로>:*)` 등록 | `/model` 명령 또는 `ANTHROPIC_MODEL` 환경변수로 변경 |
| **opencode** | `%USERPROFILE%\.config\opencode\skills\es0-file-transfer\` | `%USERPROFILE%\.config\opencode\opencode.json`<br>`permission.bash`에 `"<exe 경로> *": "allow"` 등록 | `/models` 명령 또는 `opencode.json`의 `"model"` 키 변경 |

---

### 3.4 모의데이터 안내 (`mock_data` 3종 및 `FakeFtcDriver`)

개인정보 및 민감정보가 전혀 포함되지 않은 **송수신 시연용 샘플 파일 3종([`mock_data/`](mock_data/))**과 **망간SW 미설치 심사 환경을 위한 내장 시뮬레이션 드라이버([`FakeFtcDriver`](src/es0_file_transfer/adapters/fake/driver.py))**를 제공합니다.

| 연번 | 파일명 (경로) | 용도 및 데이터 구성 | 투입 방법 |
| :---: | :--- | :--- | :--- |
| **1** | [`mock_data/weather_20261012_1300.csv`](mock_data/weather_20261012_1300.csv) | • **용도**: 파일 송신(`send`) 및 시각·정규식 필터 기반 선별 수신(`receive --name-regex`) 시연용<br>• **내용**: 지점코드, 관측일시, 기온, 강수량, 풍속 등으로 구성된 공개 기상 통계 모의 데이터 | `es0-file-transfer send "mock_data\weather_20261012_1300.csv" --dry-run` 또는 에이전트에게 자연어로 전송 지시 |
| **2** | [`mock_data/daily_analysis_report.pdf`](mock_data/daily_analysis_report.pdf) | • **용도**: 다중 파일 동시 송신 및 파일 크기·SHA-256 해시 무결성 검증 시연용<br>• **내용**: 일일 기상·재난 분석 요약 보고서 모의 문서(PDF) | `es0-file-transfer send "mock_data\weather_20261012_1300.csv" "mock_data\daily_analysis_report.pdf" --dry-run` |
| **3** | [`mock_data/handover_summary_memo.txt`](mock_data/handover_summary_memo.txt) | • **용도**: 망간 클립보드 텍스트 전송(`clipboard --text-file`) 시연용<br>• **내용**: 업무망 전달용 주요 현안 및 요약 텍스트 메모(UTF-8) | `es0-file-transfer clipboard --text-file "mock_data\handover_summary_memo.txt" --dry-run` |
| **4** | [`src/es0_file_transfer/adapters/fake/driver.py`](src/es0_file_transfer/adapters/fake/driver.py) | • **용도**: 망간SW가 없는 심사위원 PC에서 받은파일함 목록, 다운로드 횟수 차감, 결재 승인/반려, 타임아웃 복구를 완벽히 재현하는 시뮬레이션 데이터 | `.\.venv\Scripts\pytest.exe -m "not live" -v` 실행 시 자동 투입 |

- **원본 자료 보호 원칙 준수**: `send` 및 `clipboard`에 투입되는 모든 원본 파일은 **읽기 전용**으로만 접근하여 파일 크기와 SHA-256 해시만 산출하며, 원본 파일의 수정·이동·삭제를 일체 수행하지 않습니다.

---

### 3.5 기능 사용 순서 (핵심 흐름 1 ~ 3)

#### [핵심 흐름 1] 다중 파일 '내게 보내기' 망간 송신 및 결재 상태 검증 (`send`)
1. **시나리오**: 인터넷망에서 생성한 분석 데이터(`weather_20261012_1300.csv`)와 보고서(`daily_analysis_report.pdf`)를 업무망으로 송신하고 승인 여부를 확인합니다.
2. **AI 에이전트 자연어 명령**:
   > *"mock_data 폴더의 기상 CSV 파일과 일일 분석 보고서 PDF를 '기상관측 자료 반입'이라는 제목으로 업무망으로 보내줘."*
3. **CLI 실행 명령 (심사위원 터미널 직접 구동 가능)**:
   ```powershell
   # [1단계: 사전 검증 (--dry-run)] 망간SW 미설치 PC에서도 즉시 결과 JSON 확인 가능
   es0-file-transfer send "mock_data\weather_20261012_1300.csv" "mock_data\daily_analysis_report.pdf" --title "기상관측 자료 반입" --desc "일일 기상관측 통계 및 분석 보고서" --dry-run

   # [2단계: 실제 송신 실행] 망간SW 자동 제어 및 보낸파일함 결재 확인
   es0-file-transfer send "mock_data\weather_20261012_1300.csv" "mock_data\daily_analysis_report.pdf" --title "기상관측 자료 반입" --desc "일일 기상관측 통계 및 분석 보고서"
   ```
4. **결과 확인**:
   - `stdout`으로 출력된 표준 JSON 봉투에서 `"ok": true`, 생성된 고유 송신 ID(`data.tx_id`: `기상관측 자료 반입 - YYYY-MM-DD HH:MM:SS`), 각 파일의 `sha256` 해시값, 보낸 파일함 결재 검증 결과(`data.verification.status: "approved"`)를 확인합니다.

#### [핵심 흐름 2] 자연어 시점·파일명 조건 해석 기반 스마트 선별 수신 (`receive`)
1. **시나리오**: 업무망 PC에서 받은 파일함의 여러 게시물 중 사용자가 원하는 시점과 파일명 조건에 맞는 첨부파일만 선별하여 다운로드합니다.
2. **AI 에이전트 자연어 명령**:
   > *"오늘 13시쯤에 수신된 기상 관련 CSV 파일만 찾아서 받아줘."*
3. **에이전트 파라미터 변환 및 CLI 실행 명령**:
   - 에이전트는 자연어 *"오늘 13시쯤"*을 ISO 8601 시각 범위(`--since`, `--until`)로, *"기상 관련 CSV"*를 정규식(`--name-regex`)으로 변환하여 1-Shot 호출합니다:
   ```powershell
   # 기본 수신 (--dest 생략 시 망간SW 기본 다운로드 폴더에 원본 그대로 저장)
   es0-file-transfer receive --since "2026-10-12T12:50" --until "2026-10-12T13:10" --name-regex "weather.*\.csv$"

   # 특정 폴더로 이동하여 저장할 경우 (--on-conflict suffix로 중복 파일 덮어쓰기 방지)
   es0-file-transfer receive --dest "D:\work\received" --since "2026-10-12T12:50" --until "2026-10-12T13:10" --name-regex "weather.*\.csv$" --on-conflict suffix
   ```
4. **결과 확인**:
   - 받은 파일함 그리드 행을 사전 필터링하여 조건에 부합하는 게시물의 다중 첨부파일만 정확히 다운로드하고, 완료 알림 팝업을 자동 정리한 뒤 최종 저장 경로(`final_path`), 파일 크기(`size`), `sha256` 해시를 JSON으로 반환합니다.

#### [핵심 흐름 3] 클립보드 텍스트 전송, 송신 이력 조회 및 시스템 자가진단 (`clipboard` / `history` / `settings` / `doctor`)
1. **클립보드 텍스트 즉시 전송 (`clipboard`)**:
   ```powershell
   # 사전 검증 (--dry-run: 망간SW 미설치 PC에서도 즉시 검증 가능)
   es0-file-transfer clipboard --text "업무망 전달용 긴급 요약 통계 텍스트입니다." --dry-run

   # 텍스트 파일 내용을 망간 클립보드로 사전 검증 / 실제 송신
   es0-file-transfer clipboard --text-file "mock_data\handover_summary_memo.txt" --dry-run
   es0-file-transfer clipboard --text-file "mock_data\handover_summary_memo.txt"
   ```
2. **보낸 파일함 결재 이력 조회 (`history`) 및 세션 시간 설정 (`settings`)**:
   ```powershell
   # 최근 송신 이력 5건의 제목, 시각, 결재 상태만 간추려 조회 (--fields 출력량 제어)
   es0-file-transfer history --limit 5 --fields title,sent_at,status,approval_state

   # 망간SW 세션 유지시간 조회 및 999분 연장
   es0-file-transfer settings get
   es0-file-transfer settings set --session-timeout 999
   ```
3. **환경 자가진단 및 UI 트리 덤프 (`doctor`)**:
   ```powershell
   # 설정 파일, 망간SW 실행 파일, 프로필, 에이전트 권한 등록 상태 일괄 점검
   es0-file-transfer doctor
   ```

---

### 3.6 알려진 제약 사항 및 오픈소스 라이선스

#### 가. 운영상 제약사항 및 보안 주의사항
1. **실제 UI 제어 대상 환경**: 실제 망간 송수신(`--dry-run` 제외)은 Windows 10/11 환경에 휴네시온 i-oneNet 자료교환클라이언트(`FTC_Client_Main.exe`)가 설치 및 로그인 가능한 상태여야 작동합니다.
2. **기관 보안 정책(차단 확장자) 준수**: 기관 망간전송 정책상 `.exe`, `.bat`, `.dll` 등 실행 파일은 반출입이 차단될 수 있습니다. 본 도구는 보안 정책을 우회하지 않으며, 망간SW가 거부 팝업을 띄우면 이를 읽어 표준 오류코드(`E_LEGACY_REJECTED`, 종료코드 7)와 사유를 반환합니다.
3. **다운로드 횟수 한도 보호**: 망간SW는 첨부파일별 다운로드 허용 횟수(예: 3회)가 제한되어 있으므로, 필터 없이 `receive`를 호출하면 미수신(`download_count == 0`) 파일만 내려받도록 보호 정책이 적용되어 있습니다.
4. **단일 실행 잠금(Mutex) 및 화면 포커스 비탈취**: 동시에 여러 프로세스가 망간SW GUI를 조작해 충돌하는 것을 막기 위해 명명된 뮤텍스(`Local\ES0_FILE_TRANSFER`)로 동시 실행을 차단(`E_BUSY`, 종료코드 9)하며, 사용자 업무 방해를 막기 위해 `SetForegroundWindow`(포커스 탈취) 및 `SW_HIDE`를 사용하지 않습니다.
5. **개인정보 및 자격증명 노출 원천 차단**:
   - 망간 접속용 ID·비밀번호(`user_id`, `user_pw`)는 저장소 외부(`%LOCALAPPDATA%\ES0\es0-file-transfer\config.ini`)에만 보관되며, 출력(`doctor` 포함) 및 감사 로그(`JSONL`)에서 원천 마스킹됩니다.
   - 소스코드, 단위 테스트, 설계 문서 내 모든 예시 데이터는 비식별화(`홍길동` 등)되어 있으며 어떠한 실제 계정 정보도 포함하지 않습니다.

#### 나. 오픈소스 및 외부 라이브러리 라이선스 (재배포 제한 구성요소 없음)
본 프로젝트의 자체 소스코드는 **[MIT 라이선스](LICENSE)**이며, 사용한 외부 라이브러리 5종 모두 범정부 공동활용 구축 및 무상 복제·수정·재배포에 **어떠한 제약도 없는 허용적 오픈소스 라이선스**만 사용하였습니다([`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt) 수록).
- **재배포가 제한되는 오픈소스·외부 라이브러리**: **해당 없음 (0건)**
- **비공식 도구 및 상표권 고지**: 이 프로젝트는 휴네시온(Hunesion) 및 i-oneNet 제품과 관계없는 독립적인 비공식 자동화 도구입니다. 대상 레거시 상용 SW(`FTC_Client_Main.exe`) 바이너리는 산출물에 일체 포함하지 않으며, 기관 PC에 기설치된 클라이언트를 외부에서 Windows 표준 UIA 인터페이스로만 제어합니다.

| 연번 | 오픈소스 라이브러리 | 역할 | 라이선스 | 재배포 제한 여부 |
| :---: | :--- | :--- | :---: | :---: |
| **1** | `pydantic` (`>=2.7.0`) | 입출력 데이터 모델 검증 및 JSON Schema 생성 | MIT License | 제한 없음 |
| **2** | `pywinauto` (`>=0.6.8`) | Windows UI Automation(UIA) 컨트롤 탐색·제어 | BSD 3-Clause License | 제한 없음 |
| **3** | `pywin32` (`>=306`) | Win32 메시지(`PostMessage`), 클립보드, 뮤텍스 제어 | PSF License | 제한 없음 |
| **4** | `comtypes` | Windows COM 인터페이스 및 UIA 브리지 | MIT License | 제한 없음 |
| **5** | `PyInstaller Bootloader` | 단독 실행 파일(`es0-file-transfer.exe`) 패키징 | GPL-2.0 with Bootloader Exception | 제한 없음 (실행물 자유 재배포 명시적 허용) |

---

## 4. 설계 문서 색인

상세 아키텍처 결정 기록(ADR)과 모듈별 설계 명세는 [`docs/design/00-index.md`](docs/design/00-index.md) 및 아래 문서를 참조하십시오.

| 번호 | 문서 경로 | 핵심 내용 |
| :---: | :--- | :--- |
| **01** | [`docs/design/01-requirements.md`](docs/design/01-requirements.md) | 목표, 범위, 7대 Agent-First 원칙, 기능·비기능 요구사항 |
| **02** | [`docs/design/02-user-scenarios.md`](docs/design/02-user-scenarios.md) | 행위자 정의 및 핵심 사용자 시나리오 10종 (UC-01 ~ UC-10) |
| **03** | [`docs/design/03-architecture.md`](docs/design/03-architecture.md) | 3-Tier 개념도, 6계층 구조, `FtcDriver` 프로토콜, 모듈 배치 |
| **04** | [`docs/design/04-data-flow.md`](docs/design/04-data-flow.md) | 파일·설정·감사 로그 데이터 흐름도(DFD) 및 수신 선별 규칙 |
| **05** | [`docs/design/05-control-flow.md`](docs/design/05-control-flow.md) | 공통 명령 파이프라인, 세션 상태기계, `send`/`receive` 시퀀스 |
| **06** | [`docs/design/06-cli-contract.md`](docs/design/06-cli-contract.md) | 전역·명령별 CLI 인자, JSON 봉투 규격, 오류코드 ↔ 종료코드 계약 |
| **07** | [`docs/design/07-tech-stack.md`](docs/design/07-tech-stack.md) | 언어, 라이브러리, 정적 분석 도구 및 빌드 파이프라인 |
| **08** | [`docs/design/08-configuration.md`](docs/design/08-configuration.md) | `config.ini` 스키마, 망별 프로필(`internet`/`intranet`), 하네스 권한 등록 |
| **09** | [`docs/design/09-test-strategy.md`](docs/design/09-test-strategy.md) | 단위·계약(`FakeFtcDriver`)·실측(`live`) 3계층 테스트 전략 |
| **10** | [`docs/design/10-project-management.md`](docs/design/10-project-management.md) | Git 브랜치·버전 원칙, 마일스톤(M0~M7) 및 완료 기준 |
| **11** | [`docs/design/11-risks.md`](docs/design/11-risks.md) | 기술·운영·보안 위험 등록부(R1~R14) 및 완화 대책 |
| **12** | [`docs/design/12-decisions.md`](docs/design/12-decisions.md) | 아키텍처 결정 기록(ADR D-01 ~ D-18) 및 설계 가정 |
| **부록** | [`docs/legacy/ui-diff-intranet.md`](docs/legacy/ui-diff-intranet.md) | 인터넷망 vs 업무망 망간SW(`FTC_Client_Main.exe`) UI 식별자 실측 비교 |
