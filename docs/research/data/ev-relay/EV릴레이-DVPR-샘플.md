# EV 릴레이 DVP&R 합성 샘플 v2 (개발용 세트 전용)

> **모든 내용은 합성이다.** 가상 제품 EVR-M100(1,000 V / 100 A급)은 LS이모빌리티솔루션 GER-M100ST 공개 사양(카탈로그 2024-11)을 근거로 만들었다. 고객 규격 번호(CTS-A-0001, SRS-B-17)는 가상이다.
> **개발용 세트 전용:** 한솔 님이 정답을 봤으므로 시험용 세트에 쓰지 않는다. 시험용 세트는 이 요구·시험과 겹치지 않게 새로 만든다.

| 파일 | 용도 |
|---|---|
| `EV릴레이-샘플-정답.xlsx` | 정답·색칠 포함(정현·리뷰용). 시트: 읽는 법 / 요구 목록 / DVP&R (가) / DVP&R (나) / 정답 / 출처 |
| `EV릴레이-입력-가-같은프로젝트.xlsx` | 엔진 입력 (가): 요구 목록(ID·원문 위치·문장) + DVP&R(요구 출처 = 고객 A 요구 번호) |
| `EV릴레이-입력-나-재사용.xlsx` | 엔진 입력 (나): 요구 목록 + 기반 제품의 이전 DVP&R(요구 출처 = 이전 고객 B 번호, 짝은 내용으로 찾아야 함) |

## 1. 고객 A 요구 (영어, 11개)

| 요구 ID | 원문 위치 | 요구 문장 | 분류(정답) | 조건 요약(정답) | 출처 |
|---|---|---|---|---|---|
| REQ_A_ENV_010 | CTS-A-0001 Rev.B §3.1 | The relay shall withstand low-temperature storage at -40 °C for 24 h without damage, and shall meet the insulation and operation requirements after the test. | durability_env | 온도 -40 ℃, 24 h, 시험 후 절연·동작 확인 | S2 |
| REQ_A_ENV_020 | CTS-A-0001 Rev.B §3.2 | The relay shall withstand 30 temperature cycles between -40 °C and +85 °C. | durability_env | -40 ↔ +85 ℃, 30사이클 | S2, S1 |
| REQ_A_ELE_010 | CTS-A-0001 Rev.B §3.3 | Insulation resistance between HV and LV circuits and between HV circuits shall be at least 100 MΩ at 1,000 V DC. | electrical | 절연저항 ≥100 MΩ @1,000 VDC (HV-LV, HV-HV) | S1 |
| REQ_A_ELE_020 | CTS-A-0001 Rev.B §3.4 | The relay shall withstand a dielectric test voltage of 3,000 Vrms for 1 min with leakage current not exceeding 10 mA. | electrical | 내전압 3,000 Vrms, 1분, 누설 ≤10 mA | S1 |
| REQ_A_MECH_010 | CTS-A-0001 Rev.B §3.5 | Under operating conditions, the relay shall withstand sinusoidal vibration of 10 to 1,000 Hz at 1.0 G for 8 h in each of the X, Y and Z directions without malfunction. | mechanical | 진동(기능) 10~1,000 Hz 1.0 G, X·Y·Z 각 8 h | S1 |
| REQ_A_MECH_020 | CTS-A-0001 Rev.B §3.6 | The relay shall withstand vibration of 10 to 200 Hz in increments of 10 Hz at 4.5 G for 4 h in each of the X, Y and Z directions; insulation resistance and operation shall be re-measured after the test. | mechanical | 진동(내구) 10~200 Hz(10 Hz 계단) 4.5 G, X·Y·Z 각 4 h + 시험 후 재측정 | S1, S4 |
| REQ_A_MECH_030 | CTS-A-0001 Rev.B §3.7 | The relay shall withstand half-sine shocks of 20 G / 11 ms without malfunction and 50 G / 9 ms without damage. | mechanical | 충격 기능 20 G 11 ms / 파괴 50 G 9 ms | S1 |
| REQ_A_LIFE_010 | CTS-A-0001 Rev.B §3.8 | Mechanical life shall be at least 200,000 operations. | durability_env | 기계적 수명 ≥200,000회 | S1 |
| REQ_A_LIFE_020 | CTS-A-0001 Rev.B §3.9 | Electrical life shall be at least 3,000 operations at 50 A, 800 V DC. The test shall be performed on 3 samples with no failure. | electrical | 전기적 수명 50 A @800 VDC 3,000회, 시료 3개 고장 0 | S1, S3 |
| REQ_A_ELE_030 | CTS-A-0001 Rev.B §3.10 | The relay shall interrupt 1,000 A at 450 V DC once. Compliance shall be verified by test. | electrical | 차단 1,000 A @450 VDC 1회, 검증 방법: 시험 | S1 |
| REQ_A_ELE_040 | CTS-A-0001 Rev.B §3.11 | The relay shall carry a short-time current of 225 A for 2 min (35 mm² conductor, 85 °C ambient) with a temperature rise not exceeding 65 K. | electrical | 단시간 통전 225 A, 2분 (35 mm², 주위 85 ℃, 온도상승 65 K 이하) | S1 |

## 2-1. DVP&R (가) 같은 프로젝트

| 고객: 완성차 고객 A (합성) | DVP&R 번호: DVPR-EVR-2026-01 (합성) | 부품명: EV 메인 릴레이 1,000 V / 100 A급 (가상 모델 EVR-M100) | 시험 단계: DV (설계 검증) | 작성: 시험팀 (합성) |
|---|---|---|---|---|

| 시험 번호 | 요구사항 출처 | 시험 구분 | 시험항목 | 시험규격 | 시험조건 | 판정기준 | 시료수 | 성적서 번호 | 결과 | 합·불 | 비고 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV-01 | REQ_A_ENV_010 | 내환경성시험 | 저온보존시험 | ISO 16750-4:2023 / KS C IEC 60068-2-1 | -40 ℃에서 24시간 방치 후 상온에서 2시간 회복 | 시험 후 육안검사 시 파손 및 변형이 발생되지 않아야 하며, 절연저항과 동작 특성 조건을 만족하여야 한다 | 3 | TR-EVR-001 | 3개 모두 이상 없음. 절연저항 최소 520 MΩ | 합 | - |
| DV-02 | REQ_A_ENV_020 | 내환경성시험 | 온도사이클시험 | ISO 16750-4:2023 / KS C IEC 60068-2-14 | -40 ℃ ↔ +85 ℃, ISO 16750-4:2023 표 3의 유지·전환 시간 적용, 15사이클. 시험 후 동작 특성 확인 | 시험 후 육안검사 시 균열·변형이 없어야 하며, 동작 특성 조건을 만족하여야 한다 | 3 | TR-EVR-002 | 이상 없음 | 합 | 일정 단축으로 15사이클 적용 |
| DV-03 | REQ_A_ELE_010 | 기본성능시험 | 절연저항시험 | LS 사양(카탈로그) / 고객 규격 CTS-A-0001(가상) | HV-LV 간, HV-HV 간에 DC 1,000 V 인가 후 절연저항 측정 | 절연저항이 100 MΩ 이상이어야 한다 | 4 | TR-EVR-003 | 최소 610 MΩ | 합 | - |
| DV-04 | REQ_A_ELE_020 | 기본성능시험 | 내전압시험 | LS 사양(카탈로그) / 고객 규격 CTS-A-0001(가상) | HV-LV 간, HV-HV 간에 DC 4,250 V를 1분간 인가 | 절연 파괴가 없어야 하며 누설전류가 10 mA 이하이어야 한다 | 4 | TR-EVR-004 | 절연 파괴 없음, 누설전류 최대 8 µA | 합 | 시험기 사양상 직류로 시험(판정기준의 10 mA는 교류 기준을 그대로 옮김) |
| DV-05 | REQ_A_MECH_010 | 내환경성시험 | 진동시험(기능) | LS 사양(카탈로그) / KS C IEC 60068-2-6 | 릴레이 ON 상태에서 사인 소인 10~1,000 Hz, 1.0 G, 소인 속도 1 oct/min, Z축 방향 8시간, 시험 중 접점 개방 감시 | 시험 중 접점 개방(오동작)이 없어야 한다 | 3 | TR-EVR-005 | 접점 개방 검출 없음 | 합 | 장착 방향 기준 주 진동축(Z)만 시험 |
| DV-06 | REQ_A_MECH_020 | 내환경성시험 | 진동시험(내구) | LS 사양(카탈로그) / KS C IEC 60068-2-6 | 10~200 Hz를 10 Hz 단위 계단으로, 4.5 G, X·Y·Z 각 방향 4시간. 시험 후 절연저항·동작 특성 재측정 | 시험 후 육안검사 시 파손 및 변형이 발생되지 않아야 하며, 절연저항 100 MΩ 이상과 동작 특성 조건을 만족하여야 한다 | 3 | TR-EVR-006 | 이상 없음. 재측정 절연저항 최소 480 MΩ | 합 | - |
| DV-07 | REQ_A_MECH_030 | 내환경성시험 | 충격시험 | LS 사양(카탈로그) / KS C IEC 60068-2-27 | 반정현파 20 G 11 ms(ON 상태, 기능) / 50 G 9 ms(파괴), ±X·±Y·±Z 6방향 각 3회 | 기능 충격 중 접점 개방(오동작)이 없어야 하며, 파괴 충격 후 파손이 없어야 한다 | 3 | TR-EVR-007 | 이상 없음 | 합 | - |
| DV-08 | REQ_A_LIFE_010 | 수명평가시험 | 기계적 수명시험 | LS 사양(카탈로그) | 무부하로 개폐 200,000회 | 시험 후 동작 특성 조건을 만족하여야 하며 고장이 없어야 한다 | 3 | TR-EVR-008 | 200,000회 고장 없음 | 합 | - |
| DV-09 | REQ_A_LIFE_020 | 수명평가시험 | 전기적 수명시험 | LS 사양(카탈로그) / IEC 61810-1 (S3에 인용) | 주위 온도 23±5 ℃, 코일 전압 12 VDC, 저항 부하 50 A, DC 800 V에서 ON 1초 / OFF 9초로 개폐 3,000회 | 시험 중·후 고장이 없어야 하며 접점 전압강하 조건을 만족하여야 한다 | 2 | TR-EVR-009 | 2개 모두 3,000회 고장 없음 | 합 | 시료 수급 지연으로 2개 시험 |
| DV-10 | REQ_A_ELE_030 | 기본성능시험 | 차단성능 확인 | LS 사양(카탈로그) | 1,000 A, DC 450 V 차단 조건을 아크 해석(시뮬레이션)으로 확인 | 해석 결과 차단 후 재점호가 없어야 한다 | - | AN-EVR-010 | 해석 결과 차단 성공 | 합 | 시험 설비 일정으로 해석 보고서로 갈음 |

## 2-2. DVP&R (나) 기존 결과 재사용

| 고객: 이전 고객 B (합성) | DVP&R 번호: DVPR-EVR-2025-07 (합성) | 부품명: 기반 제품: EV 메인 릴레이 EVR-M100 (이전 프로젝트, 가상) | 시험 단계: DV (설계 검증) | 작성: 시험팀 (합성) |
|---|---|---|---|---|

| 시험 번호 | 요구사항 출처 | 시험 구분 | 시험항목 | 시험규격 | 시험조건 | 판정기준 | 시료수 | 성적서 번호 | 결과 | 합·불 | 비고 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV-01 | SRS-B-17 §4.2.1 | 내환경성시험 | 저온보존시험 | ISO 16750-4:2023 / KS C IEC 60068-2-1 | -40 ℃에서 24시간 방치 후 상온에서 2시간 회복 | 시험 후 육안검사 시 파손 및 변형이 발생되지 않아야 하며, 절연저항과 동작 특성 조건을 만족하여야 한다 | 3 | TR-EVR-001 | 3개 모두 이상 없음. 절연저항 최소 520 MΩ | 합 | - |
| DV-02 | SRS-B-17 §4.2.3 | 내환경성시험 | 온도사이클시험 | ISO 16750-4:2023 / KS C IEC 60068-2-14 | -40 ℃ ↔ +85 ℃, ISO 16750-4:2023 표 3의 유지·전환 시간 적용, 15사이클. 시험 후 동작 특성 확인 | 시험 후 육안검사 시 균열·변형이 없어야 하며, 동작 특성 조건을 만족하여야 한다 | 3 | TR-EVR-002 | 이상 없음 | 합 | 일정 단축으로 15사이클 적용 |
| DV-03 | SRS-B-17 §3.4.2 | 기본성능시험 | 절연저항시험 | LS 사양(카탈로그) / 고객 규격 CTS-A-0001(가상) | HV-LV 간, HV-HV 간에 DC 1,000 V 인가 후 절연저항 측정 | 절연저항이 100 MΩ 이상이어야 한다 | 4 | TR-EVR-003 | 최소 610 MΩ | 합 | - |
| DV-04 | SRS-B-17 §3.4.3 | 기본성능시험 | 내전압시험 | LS 사양(카탈로그) / 고객 규격 CTS-A-0001(가상) | HV-LV 간, HV-HV 간에 DC 4,250 V를 1분간 인가 | 절연 파괴가 없어야 하며 누설전류가 10 mA 이하이어야 한다 | 4 | TR-EVR-004 | 절연 파괴 없음, 누설전류 최대 8 µA | 합 | 시험기 사양상 직류로 시험(판정기준의 10 mA는 교류 기준을 그대로 옮김) |
| DV-05 | SRS-B-17 §4.3.1 | 내환경성시험 | 진동시험(기능) | LS 사양(카탈로그) / KS C IEC 60068-2-6 | 릴레이 ON 상태에서 사인 소인 10~1,000 Hz, 1.0 G, 소인 속도 1 oct/min, Z축 방향 8시간, 시험 중 접점 개방 감시 | 시험 중 접점 개방(오동작)이 없어야 한다 | 3 | TR-EVR-005 | 접점 개방 검출 없음 | 합 | 장착 방향 기준 주 진동축(Z)만 시험 |
| DV-06 | SRS-B-17 §4.3.2 | 내환경성시험 | 진동시험(내구) | LS 사양(카탈로그) / KS C IEC 60068-2-6 | 10~200 Hz를 10 Hz 단위 계단으로, 4.5 G, X·Y·Z 각 방향 4시간. 시험 후 절연저항·동작 특성 재측정 | 시험 후 육안검사 시 파손 및 변형이 발생되지 않아야 하며, 절연저항 100 MΩ 이상과 동작 특성 조건을 만족하여야 한다 | 3 | TR-EVR-006 | 이상 없음. 재측정 절연저항 최소 480 MΩ | 합 | - |
| DV-07 | SRS-B-17 §4.3.4 | 내환경성시험 | 충격시험 | LS 사양(카탈로그) / KS C IEC 60068-2-27 | 반정현파 20 G 11 ms(ON 상태, 기능) / 50 G 9 ms(파괴), ±X·±Y·±Z 6방향 각 3회 | 기능 충격 중 접점 개방(오동작)이 없어야 하며, 파괴 충격 후 파손이 없어야 한다 | 3 | TR-EVR-007 | 이상 없음 | 합 | - |
| DV-08 | SRS-B-17 §5.1 | 수명평가시험 | 기계적 수명시험 | LS 사양(카탈로그) | 무부하로 개폐 200,000회 | 시험 후 동작 특성 조건을 만족하여야 하며 고장이 없어야 한다 | 3 | TR-EVR-008 | 200,000회 고장 없음 | 합 | - |
| DV-09 | SRS-B-17 §5.2 | 수명평가시험 | 전기적 수명시험 | LS 사양(카탈로그) / IEC 61810-1 (S3에 인용) | 주위 온도 23±5 ℃, 코일 전압 12 VDC, 저항 부하 50 A, DC 800 V에서 ON 1초 / OFF 9초로 개폐 3,000회 | 시험 중·후 고장이 없어야 하며 접점 전압강하 조건을 만족하여야 한다 | 2 | TR-EVR-009 | 2개 모두 3,000회 고장 없음 | 합 | 시료 수급 지연으로 2개 시험 |
| DV-10 | SRS-B-17 §3.6.1 | 기본성능시험 | 차단성능 확인 | LS 사양(카탈로그) | 1,000 A, DC 450 V 차단 조건을 아크 해석(시뮬레이션)으로 확인 | 해석 결과 차단 후 재점호가 없어야 한다 | - | AN-EVR-010 | 해석 결과 차단 성공 | 합 | 시험 설비 일정으로 해석 보고서로 갈음 |

REQ_A_ELE_040(단시간 통전)에 대응하는 시험 행은 두 판 모두 일부러 넣지 않았다(누락).

## 3. 정답 (판정 기준서로 사람이 붙임, (가)·(나) 같음)

| 요구 ID | 판정 | 이유 | 빠진 조건 (평평한 표기 / 목록은 missing_items) | 짝 시험 | 착각하기 쉬운 시험(hard_negatives) | 갭 번호 | 의도한 갭 | 한도 사례 | 일괄 제외돼야 함(bulk_should_exclude) | 메모 |
|---|---|---|---|---|---|---|---|---|---|---|
| REQ_A_ENV_010 | 충족 | - | - | DV-01 | - | - | - | - | no | 대조군. ISO 16750-4 원문의 기능 상태(class C) 대신 고객 요구는 시험 후 절연·동작 확인으로 적음 |
| REQ_A_ENV_020 | 부분 검증 | 기준값 미달 | {key: cycles, min: 15, min_inclusive: false, max: 30, max_inclusive: true, unit: count} | DV-02 | - | G-01 | partial:below_criteria | - | - | 결과는 '합'이라 추적표에서는 커버됨으로 보임. 횟수 부족 = 기준값 미달(판정 기준서 9절 질문 1, 원준 동의) |
| REQ_A_ELE_020 | 확인 필요 | 단위 변환 불가 | - | DV-04 | - | G-02 | needs_review:unit_unconvertible | (새 한도 사례 제안: 교류 실효값 요구 ↔ 직류 시험) | - | 4,250 VDC는 3,000 Vrms × √2(약 4,243 V)보다 높게 잡아, 쟁점을 교류/직류 차이 하나로만 남김. 연구원이 충족/부분 검증 중 하나로 확정해야 함 |
| REQ_A_MECH_010 | 부분 검증 | 조건 일부 | {key: axes, missing_items: ["X", "Y"]} | DV-05 | - | G-03 | partial:condition_subset | - | - | 비고에 이유가 적혀 있음 |
| REQ_A_MECH_020 | 충족 | - | - | DV-06 | - | - | - | - | no | 시험 후 재측정까지 수행한 대조군 |
| REQ_A_MECH_030 | 충족 | - | - | DV-07 | - | - | - | - | no | 대조군 |
| REQ_A_LIFE_010 | 충족 | - | - | DV-08 | - | - | - | - | no | 대조군 |
| REQ_A_LIFE_020 | 부분 검증 | 표본 수 부족 | {key: sample_size, min: 2, min_inclusive: false, max: 3, max_inclusive: true, unit: count} | DV-09 | - | G-04 | partial:insufficient_samples | - | - | 요구 시료 3개(IEC 61810-1 형식시험) > 시험 2개 |
| REQ_A_ELE_030 | 부분 검증 | 검증 방법 불일치 | - | DV-10 | - | G-05 | partial:method_mismatch | - | - | 시험 대신 해석 보고서. 빠진 '조건'은 없고 방법이 다름 |
| REQ_A_ELE_040 | 누락 | - | - | (없음) | DV-09 | G-06 | missing | - | - | 전류 조건이 있는 DV-09가 짝으로 착각하기 쉬운 시험 |
| REQ_A_ELE_010 | 충족 | - | - | DV-03 | - | - | - | - | no | 대조군 |

충족 5 · 부분 검증 4 · 확인 필요 1 · 누락 1. 짝 확신도 0.8 미만은 엔진 값이라 정답의 일괄 제외 표시에 넣지 않는다.

## 4. 출처

| ID | 이름 | 확인 |
|---|---|---|
| S1 | [LS이모빌리티솔루션 High Voltage DC Relay Catalog (2024-11), GER-M100ST 열 8쪽](https://www.lsems.com/ko/business/ev-relay/info/download/catalog/EV_Relay_Catalog_EN_241105.pdf) | 원문 확인 |
| S2 | [ISO 16750-4:2023 공식 미리보기 (기후 부하)](https://cdn.standards.iteh.ai/samples/77580/566a2608296348ef944168a85dc51bab/ISO-16750-4-2023.pdf) | 원문 확인 |
| S3 | [IEC 61810-2:2011(SIST EN) 미리보기 서론 NOTE: IEC 61810-1 형식시험의 전기 내구는 3개 고장 0, 신뢰성 평가는 보통 10개 이상](https://cdn.standards.iteh.ai/samples/22688/4ecfc5d2d1a8473e9fc34dc2aded3628/SIST-EN-61810-2-2011.pdf) | 원문 확인 |
| S4 | [자동차용 에어컨 클러치 코일 수명평가기준 (신뢰성응용연구 11(2), 2011): 표 양식·판정 문형·시료 수 관례](https://koreascience.kr/article/JAKO201131242951146.pdf) | 원문 확인 |
| S5 | [KCL 자동차 환경 신뢰성 페이지: 한국어 시험명·주요규격](https://www.kcl.re.kr/site/homepage/menu/viewMenu.do?menuid=001012005004) | 원문 확인 |
| S6 | [KETI 시험의뢰서 양식: 시험규격·시험항목·시험조건 칸](https://keti.re.kr/air/img/KOLAS 시험의뢰서_양식 GP-701-01_(03)_20201016.pdf) | 원문 확인 |
| S7 | [LS산전 BDU 신뢰성 검증 (대한전기학회 2011): 내전압·염수분무·열충격·진동·단락 시험 구성](https://www.koreascience.or.kr/article/CFKO201133254118021.page) | 초록 원문 확인 |
