# 분석 결과 저장 — 실제 DB 끝까지 확인 (단계 A·E)

| 항목 | 내용 |
|---|---|
| 날짜 | 2026-11-25 |
| 근거 | [Spec-save-results.md](../Spec-save-results.md) SC-201~209, [Plan-save-results.md](../Plan-save-results.md) 단계 A·E |
| 환경 | 로컬 서버(uvicorn) + Supabase `ls-hackathon`(실제), `claude-opus-5-5` low, 지시문 0.5.0 |
| 방법 | 화면 역할 스크립트: 시험 사용자 A·B 생성(관리자 API) → A 토큰으로 검토 건·보관함 업로드·documents 행(RLS 경유) → `POST /api/py/cases/{id}/analyze` → DB 확인 → B·A 재요청 → 전부 삭제 |

## 단계 A: 0006 마이그레이션 확인 (되돌리는 트랜잭션)
| 확인 | 결과 |
|---|---|
| 같은 검토 건에 진행 중 실행 두 개 | 막힘 (Pass) |
| 실패한 실행 뒤 새 실행 | 들어감 (Pass) |
| 성공한 실행 뒤 새 실행 | 막힘 (Pass) |
| A가 보는 보관함 파일 | A 폴더만 (Pass) |
| A가 B 폴더에 올리기 | 막힘 (Pass) |
| A가 자기 폴더에 올리기 | 들어감 (Pass) |
| 보안 점검 | 변화 없음(의도한 안내 1건) |

## 단계 E: C-DEV-02 끝까지 (로컬)
| 확인 | 결과 | 판정 |
|---|---|---|
| 분석 요청 | 200, 22.9초 | Pass |
| 저장 건수 | 실행 1(성공), 요구사항 16, 시험 항목 17, 판정 16, 짝 17, 설명 6 | Pass |
| 판정 분포 | 부분 검증 4·충족 9·확인 필요 2·누락 1 = 개발용 정답 분포와 같음 | Pass (NFR-202) |
| 화면이 볼 수 있게 된 시점 | 요구사항 9.7초, 단계 기록 읽기 9.8초 → 짝 15.8초 → 판정 17.0초 | 기록 |
| 단계 기록 | extract 8.1초, match 6.5초, judge 0.2초, explain 7.0초 (모두 done) | Pass (FR-206) |
| 실행 기록 | ai_provider `claude:claude-opus-5-5@low`, prompt_version 0.5.0 | Pass (FR-202) |
| evidence | `{used_test_item_ids, notes}` (Q-1 결정) | Pass |
| B 토큰으로 같은 요청 | 404 `CASE_NOT_FOUND` | Pass (SC-203·205) |
| A가 다시 요청 | 409 `ANALYSIS_EXISTS` | Pass (SC-204) |
| 정리 | 사용자·profiles·검토 건·문서·결과·보관함 파일 모두 0건(SQL로 확인) | Pass |

- 이번 실행에서 시험 문서는 성적서 저장소(지시문 0.5.0, 배포 실측 때 생긴 행)에서 왔다. 처음 성적서일 때는 읽기가 더 걸린다(속도 2차 실측 참고).
- 실제 DB에서 도중 실패(정리)는 재현하지 않았다. 가짜 저장소 시험(`test_save_analysis.py`, `test_api_cases.py`)으로만 확인 — **No Run(실제 DB)**.

## 아직 재지 않은 것 (No Run)
- 배포 주소 끝까지(SC-207): 단계 F에서.
