# 판정 기준표 시드 v0.1 (`judgement_criteria`)

> 작성 김정현 + Claude, 2026-11-25 · 한솔 요청(PR #13 리뷰 4번): 판정 기준표를 ERD `judgement_criteria` 칸에 맞춰 시드로 바로 넣을 수 있게
> 상태: **v0.1 초안.** Spec에서 조건 키 목록이 확정되면 맞춰 고친다(새 `version_label`로 추가).

## 파일
| 파일 | 용도 |
|---|---|
| `judgement_criteria_seed_v0.1.csv` | **DB에 넣는 시드.** ERD 칸 그대로(`id`, `created_at`은 DB가 만든다). 참·거짓은 `true`/`false`, 빈칸은 NULL |
| `judgement_criteria_seed_v0.1.xlsx` | 사람이 검토하는 판. 시드 칸 + 1차 기준 ID·시험명(한)·메모, 요약 시트(부품군·근거 수준·조건 키별 행 수) |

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

## 한솔 님이 Spec에서 정해 주실 것
1. **`part_family = 'common'`**: 부품과 무관한 규격 값(ISO 16750 코드 등)에 쓰려고 넣었다. 엔진은 `part_family IN (<부품>, 'common')`으로 조회하면 된다. ERD 예시(`ev_relay or wiper_motor`)에 없는 값이라 허용 여부를 정해 주세요
2. **새 조건 키:** 정답셋 모양 4.1 목록 밖의 키를 썼다. `contact_voltage_drop`, `operate_time`, `release_time`, `dielectric_voltage`, `leakage_current`, `shock_accel`, `pulse_duration`, `axes_count`, `operations`, `field_strength`, `transient_emission_voltage`. Spec의 조건 키 목록에 넣을지 정해 주세요
3. **`dielectric_voltage`의 단위 `Vrms`:** 교류 실효값이다. 직류(VDC) 시험과 자동 변환하지 않는다(확인 필요: 단위 변환 불가로 넘김). 샘플의 확인 필요 갭이 이 경우다
4. **`axes_count`:** 진동 축(X·Y·Z)은 숫자 칸에 목록을 담을 수 없어 개수(3)로 넣었다. 축 이름은 메모에 있다. 빠진 축을 짚는 판정은 `missing_items`로 한다

## 정답셋과의 관계
- 이 표는 **엔진이 조회하는 기준값**이다. 정답 라벨은 이 표로 자동 계산하지 않고 판정 기준서(라벨링 지침서)로 사람이 붙인다(순환 검증 방지). 같은 공개 출처를 쓰는 것은 괜찮다
- 시드 값과 EV 릴레이 샘플 요구값은 같은 출처(LS 카탈로그 8쪽, ISO 16750-4:2023 5.1.1.1.2·5.1.2.1.2·5.3.1.2)에서 왔다
