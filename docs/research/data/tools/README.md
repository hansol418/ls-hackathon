# 데이터를 다시 만드는 스크립트

이 폴더의 파일은 앱 코드가 아니라 **데이터를 어떻게 만들었는지 남긴 기록**이다. 팀원이 같은 결과를 다시 만들거나, 값을 고친 뒤 새로 만들 때 쓴다. 저장소 맨 위에서 돌린다(필요한 라이브러리: `openpyxl`, 팀 `requirements.txt`에 있음). 명령의 `python`은 PC마다 이름이 다를 수 있다. 팀 가상환경이면 `.venv/Scripts/python`, Windows에서 여러 버전이 깔려 있으면 `py -3.11`로 바꿔 쓴다(한솔 리뷰 11/25).

| 스크립트 | 만드는 것 | 명령 | 확인(11/25) |
|---|---|---|---|
| `build_criteria_seed.py` | 판정 기준표 시드 `seed/judgement_criteria_seed_v0.3.csv`·`.xlsx` (130행) | `python docs/research/data/tools/build_criteria_seed.py docs/research/data/02-판정기준표-1차.xlsx docs/research/data/seed` | 다시 만든 CSV가 저장소 파일과 바이트까지 같음 |
| `add_plan_cols.py` | DVP&R 시트에 시험 계획 칸 5개(`담당`, `계획 시작`, `계획 완료`, `실제 완료`, `상태`) | `python docs/research/data/tools/add_plan_cols.py <xlsx> "DVP&R (가)" 2026-03-02 "DVP&R (나)" 2025-06-02` | 바꾸기 전 파일로 돌리면 저장소 파일과 값이 같음. 이미 칸이 있으면 건너뜀 |

- 시드의 키 이름·버전(`v0.3-2026-11-25`)은 `build_criteria_seed.py` 맨 위에서 바꾼다. 바꾸면 `seed/README.md`의 변경 기록도 같이 고친다
- 일정 값은 행 순서로만 정해서 검증 갭과 상관없다(정답 힌트가 되지 않게)
- 개발용 세트(`eval/dev`, PR #10)는 처음에 스크립트로 만든 뒤 11/25 결정(키 이름, 문서 분리, PDF, S7·S10)을 손으로 반영했다. 그래서 그 스크립트는 올리지 않았고, **개발용 세트는 저장소의 파일 자체가 원본**이다
