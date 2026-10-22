# CLI 상세 계약 명세 (references/cli.md)

## 호출 규격

```text
es0-file-transfer [전역옵션] <명령> [하위명령] [옵션]
```

### 전역 옵션
- `--config PATH`: config.ini 파일 경로
- `--profile internet|intranet`: 대상 망 프로필 강제 지정
- `--timeout SEC`: UI 응답 대기시간(1~600초)
- `--fields a,b,c`: JSON 출력에서 남길 필드 목록

---

## 명령별 상세 옵션

### `send`
```text
send PATH [PATH ...] [--title PREFIX] [--desc TEXT] [--no-verify] [--dry-run]
```
- `PATH`: 송신할 파일 또는 폴더 경로 (폴더는 내부 파일 자동 전개)
- `--title`: TX_ID 접두사 (기본: `망간전송 자동화`)
- `--desc`: 1줄 사유 설명 (개행문자는 공백 치환, 최대 100자)
- `--no-verify`: 보낸 파일함 결재 상태 확인 생략 (고속 전송 시 사용, 약 6~7초 단축)
- `--dry-run`: 송신 대상 및 메타데이터 산출 후 종료 (망간SW 미호출)

### `receive`
```text
receive [--dest DIR] [--since T] [--until T] [--name-regex RE] [--title-contains TEXT] [--id ID ...]
        [--max N] [--on-conflict suffix|skip|overwrite] [--dry-run]
```
- `--dest`: 다운로드된 파일을 최종 이동할 목적지 디렉터리 (선택, 기본: 망간SW 다운로드 폴더. 생략하거나 다운로드 폴더와 같으면 파일 이동 및 중복 접미사 `(1)` 부여를 생략하고 원본 위치에 그대로 유지)
- `--since`, `--until`: 보낸 시각 범위 (ISO 8601: `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM`, `YYYY-MM-DDTHH:MM:SS`)
- `--name-regex`: 첨부 파일명 정규식 필터
- `--title-contains`: 게시물 제목 부분 일치 필터
- `--id`: 12자리 post_id 또는 file_id (반복 가능)
- `--max`: 최대 다운로드 파일 수 (기본: 20)
- `--on-conflict`: `--dest`로 파일 이동 시 중복 파일 처리 정책 (`suffix` | `skip` | `overwrite`, 기본: `suffix`)
- `--dry-run`: 실제 다운로드 없이 후보 목록만 조회할 때 사용 (일반 수신 시에는 `--dry-run` 없이 1-shot 실행 권장)

### `clipboard`
```text
clipboard (--text TEXT | --text-file PATH | --from-os) [--dry-run]
```
- `--text`: 전송할 문자열
- `--text-file`: 전송할 텍스트 파일 경로
- `--from-os`: 현재 OS 클립보드 내용 전송

### `settings`
```text
settings get
settings set [--download-dir DIR] [--session-timeout 1..999] [--dry-run]
```

### `history`
```text
history [--limit 10] [--since T] [--title-contains TEXT]
```

### `doctor`
```text
doctor [--dump-ui PATH]
```

### `setup`
```text
setup config [--auto-detect] [--program-path PATH] [--profile internet|intranet] [--dry-run]
setup install --target antigravity|claude|opencode|all [--dry-run]
```

### `schema`
```text
schema [COMMAND]
```

### `version`
```text
version
```
