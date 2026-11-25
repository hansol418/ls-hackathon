# 판정 기준표 시드 v0.3 (`judgement_criteria`)

> 다시 만들기: [`../tools/build_criteria_seed.py`](../tools/build_criteria_seed.py)(명령은 [tools/README](../tools/README.md)). 다시 만든 CSV는 이 폴더 파일과 같다(11/25 확인)

> 작성 김정현 + Claude, 2026-11-25 · 한솔 요청(PR #13 리뷰 4번): 판정 기준표를 ERD `judgement_criteria` 칸에 맞춰 시드로 바로 넣을 수 있게
> 상태: **v0.3** (11/25). v0.2(엔진 Spec 부록 A 이름)에서 전기 수명·차단의 부하 전압 7행을 `applied_voltage`로 옮겼다(Q-101, 아래). `version_label` = `v0.3-2026-11-25`. v0.1·v0.2 파일은 지웠다(git 이력에 있음).
> DB 표 `judgement_criteria`(main `supabase/migrations`)의 칸·제약과 맞는다: 숫자 칸, `evidence_level` 값, 유일 키 중복 없음(11/25 확인). 아직 DB에 넣지 않았다

## 파일
| 파일 | 용도 |
|---|---|
| `judgement_criteria_seed_v0.3.csv` | **DB에 넣는 시드.** ERD 칸 그대로(`id`, `created_at`은 DB가 만든다). 참·거짓은 `true`/`false`, 빈칸은 NULL |
| `judgement_criteria_seed_v0.3.xlsx` | 사람이 검토하는 판. 시드 칸 + 1차 기준 ID·시험명(한)·메모, 요약 시트(부품군·근거 수준·조건 키별 행 수) |

## 한눈에
- **130행** = 조건 하나에 한 행. 한 시험(예: 열충격 −40/+85 ℃, 100사이클)은 조건마다 행이 나뉜다(`temperature` 1행 + `cycles` 1행). 같은 시험은 `standard` + `clause`가 같다
- 부품군: `ev_relay` 75행(LS 공식 카탈로그 2024-11, 1,000 V급 GER-M100ST와 500 V급 GER-100ST) · `common` 47행(ISO 16750, LV 124, UN R10) · `wiper_motor` 8행(안전판, 와이퍼 평가기준 2009)
- 근거 수준: confirmed 124 · researched 5(검색 수준 1차 값) · assumed 1(온도사이클 −40/+85 ℃ 파생값)
- 유일 키 `(part_family, standard, clause, condition_key, version_label)` 중복 없음, 모든 행에 범위(`min`/`max`) 또는 `value`가 있음을 만들 때 자동 점검했다

## 1차 기준표에서 바꾼 규칙
| 1차 칸 | 시드 |
|---|---|
| 판정 방식 "범위 포함", "허용 오차 안" | `min`·`max` 둘 다, 경계 포함(`true`) |
| "최소 이상" | `min`만(시험이 이 값 이상이어야 함) |
| "최대 이하" | `max`만(예: 저온 보관 −40 ℃ 이하, 소음 60 dBA 이하) |
| 유지 시간 / 사이클 수 | 같은 `clause`에 `duration` / `cycles` 행을 따로 만들고 `min`(이상)으로 |
| 단위 | 정답셋 모양 4.1 기준 단위(`degC`, `V`, `MOhm`, `pctRH`, `m_s2`, `count`…). 원문 단위가 변환 가능 목록에 있으면 원문 단위 유지(`min`, `ms`, `g`) |
| 확인 수준 직접 확인·확인 / 검색 | `confirmed` / `researched` |
| 에어컨 클러치 코일 평가기준 값(6행: E-V08, E-V09, E-I02, K-T07, K-T09, M-V03) | **뺐다.** 시연 부품(EV 릴레이·와이퍼)이 아니다. 1차 엑셀에는 그대로 있다 |

## v0.2 → v0.3 바뀐 키 (11/25 Q-101)
한솔 님 엔진 지시문(main `engine/adapters/ai_prompts.py`): 시험에서 걸어 주는 전압(차단·투입·내전압·과전압·절연 측정)은 `applied_voltage`, 제품이 동작하는 전원 전압 범위만 `supply_voltage`. 개폐(전기 수명) 부하 전압도 시험에서 걸어 주는 전압으로 봤다.

| 행 | v0.2 | v0.3 |
|---|---|---|
| GER-M100ST Electrical life 50 A @800 VDC, 40 A @1000 VDC, 60 A @600 VDC, 50 A @1000 VDC | `supply_voltage` | `applied_voltage` |
| GER-100ST Electrical life 200 A @450 VDC | `supply_voltage` | `applied_voltage` |
| GER-M100ST·GER-100ST Max. cut-off current (450 V) | `supply_voltage` | `applied_voltage` |

- `supply_voltage`로 남은 8행: ISO 16750-2 공급 전압 코드 A~D, ISO 16750-1 시험 전압 UA·UB, 릴레이 정격 동작 전압 2행. 정격 동작 전압은 시험 조건이 아니라 사양 값이라 그대로 두었다(한솔 님 확인 대기)
- 값·근거·행 수(130)는 그대로다

## v0.1 → v0.2 바뀐 키 (11/25 Spec 결정)
| v0.1 | v0.2 (엔진 이름) | 행 수 |
|---|---|---|
| `vibration_accel`, `shock_accel` | `acceleration` | 11 |
| `vibration_freq` | `frequency` | 4 |
| `dielectric_voltage` | `applied_voltage` (단위 `Vrms`로 교류 구분) | 2 |
| `voltage` (공급 범위, 정격 전압, 전기 수명·차단의 부하 전압, 시험 전압 UA·UB) | `supply_voltage` | 15 |
| `voltage` (절연 측정 전압, 장시간 과전압, 점프 스타트, 역극성) | `applied_voltage` | 5 |

- 값·근거·행 수(130)는 그대로다. 키 이름만 바뀌었다
- 그대로 둔 키: `cycles`(온도 사이클 등 반복 사이클), `operations`(개폐 횟수)는 이미 나뉘어 있었다. `standard`는 `{id, edition, code}` 채택(A4)

## Spec 결정 (한솔 11/25 17:38)
1. **`part_family = 'common'`**: 동의. 엔진 1차는 기준표를 쓰지 않고 2차에 `IN (<부품>, 'common')`으로 연결
2. **엔진에 없던 키**(`humidity`, `coil_voltage`, `pickup_voltage`, `contact_voltage_drop`, `operate_time`, `release_time`, `ip_code`, `chemicals`, `operating_mode`)는 이 이름 그대로 엔진 부록 A에 추가
3. **단위:** 영문 코드(`degC`, `MOhm`, `m_s2`, `pctRH`, `count`, `g`)와 기호(℃, MΩ, G)를 엔진이 모두 받는다. 교류 `Vrms` ↔ 직류는 바꾸지 않는다(확인 필요: 단위 변환 불가)

## 아직 확인할 것
- 한솔 님 목록에 없던 키: `axes_count`(진동 축 수), `transient_emission_voltage`, `noise`, `sample_size`, `insulation_resistance`. 부록 A에 있는지 확인 필요
- 진동 축: 정답셋(개발용 세트)은 목록 `axes: ["X","Y","Z"]`, 시드는 숫자 칸에 목록을 못 담아 `axes_count: 3`. ERD `value`가 숫자 칸이라 이렇게 뒀다. 엔진이 축 이름 목록을 기준표에서 읽어야 하면 칸 모양을 정해야 한다

## 정답셋과의 관계
- 이 표는 **엔진이 조회하는 기준값**이다. 정답 라벨은 이 표로 자동 계산하지 않고 판정 기준서(라벨링 지침서)로 사람이 붙인다(순환 검증 방지). 같은 공개 출처를 쓰는 것은 괜찮다
- 시드 값과 EV 릴레이 샘플 요구값은 같은 출처(LS 카탈로그 8쪽, ISO 16750-4:2023 5.1.1.1.2·5.1.2.1.2·5.3.1.2)에서 왔다
