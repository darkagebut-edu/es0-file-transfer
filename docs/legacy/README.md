# legacy — 이전 프로젝트 UI 분석 자료

출처: 이전 프로젝트 `rda-file-transfer` v2 (로컬 `D:\02. Anti_Gravity\30. 스킬_망간SW`)의 `docs/ui_analysis/`, `references/FTC_AUTOMATION_GUIDE.md`. 2026-10-12 복사, 내용 무수정.

용도: 새 구현의 근거 자료(창·컨트롤 식별자, 화면 이동 순서, Win32 조작 기법). **v2 코드는 가져오지 않는다.**

| 파일 | 내용 |
|---|---|
| [ui_analysis/망간전송SW_UI분석_및_pywinauto_제어명세서.md](ui_analysis/망간전송SW_UI분석_및_pywinauto_제어명세서.md) | 화면별 컨트롤 전수 목록, 기능 계층표, 제어 절차 |
| [FTC_AUTOMATION_GUIDE.md](FTC_AUTOMATION_GUIDE.md) | DevExpress 제어 기법 요약 |
| `ui_analysis/dumps/*.txt` | UIA 컨트롤 트리 덤프 (인터넷망) |
| `ui_analysis/screens/*.png` | 화면 캡처 (인터넷망) |

주의:
- 모든 자료는 **인터넷망** 망간SW 기준이다. 업무망 차이는 실측 후 `ui-diff-intranet.md`에 기록한다.
- 덤프·스크린샷에 실명·계정 ID·소속이 포함되어 있다. 공개는 사용자 결정(D-18)에 따른 것이며, GitHub 공개 전에 다시 확인한다 (위험 R11).
- 문서 안의 `ftc_cli.exe`, `FileRelocatorSubagent` 등은 v2 용어다. 새 설계의 이름은 [../design/](../design/)을 따른다.
