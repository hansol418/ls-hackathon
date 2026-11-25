# EV 릴레이 한국어 DVP&R 합성 샘플 (중간 점검용)
> **모든 내용은 합성이다.** 가상 제품 'EVR-M100'(1,000 V / 100 A급)은 LS이모빌리티솔루션 GER-M100ST 공개 사양을 근거로 만든 가상 모델이다. 고객 규격 번호 CTS-A-0001은 가상이다.
> 출처: LS 공식 카탈로그(2024-11), ISO 16750-4:2023, IEC 61810-1·-2, 클러치 코일 평가기준(2011), KCL·KETI 양식. 엑셀판: `EV릴레이-DVPR-샘플.xlsx`

## 1. 고객 A 요구 (영어, 11개)

| 요구 ID | 요구 문장 | 조건 요약 | 출처 |
|---|---|---|---|
| REQ_A_ENV_010 | The relay shall withstand low-temperature storage at -40 °C for 24 h without damage, and shall meet the insulation and operation requirements after the test. | 온도 -40 ℃, 24 h, 시험 후 절연·동작 확인 | S2 |
| REQ_A_ENV_020 | The relay shall withstand 30 temperature cycles between -40 °C and +85 °C. | -40 ↔ +85 ℃, 30사이클 | S2, S1 |
| REQ_A_ELE_010 | Insulation resistance between HV and LV circuits and between HV circuits shall be at least 100 MΩ at 1,000 V DC. | 절연저항 ≥100 MΩ @1,000 VDC (HV-LV, HV-HV) | S1 |
| REQ_A_ELE_020 | The relay shall withstand a dielectric test voltage of 3,000 Vrms for 1 min with leakage current not exceeding 10 mA. | 내전압 3,000 Vrms, 1분, 누설 ≤10 mA | S1 |
| REQ_A_MECH_010 | Under operating conditions, the relay shall withstand sinusoidal vibration of 10 to 1,000 Hz at 1.0 G for 8 h in each of the X, Y and Z directions without malfunction. | 진동(기능) 10~1,000 Hz 1.0 G, X·Y·Z 각 8 h | S1 |
| REQ_A_MECH_020 | The relay shall withstand vibration of 10 to 200 Hz in increments of 10 Hz at 4.5 G for 4 h in each of the X, Y and Z directions; insulation resistance and operation shall be re-measured after the test. | 진동(내구) 10~200 Hz(10 Hz 계단) 4.5 G, X·Y·Z 각 4 h + 시험 후 재측정 | S1, S4 |
| REQ_A_MECH_030 | The relay shall withstand half-sine shocks of 20 G / 11 ms without malfunction and 50 G / 9 ms without damage. | 충격 기능 20 G 11 ms / 파괴 50 G 9 ms | S1 |
| REQ_A_LIFE_010 | Mechanical life shall be at least 200,000 operations. | 기계적 수명 ≥200,000회 | S1 |
| REQ_A_LIFE_020 | Electrical life shall be at least 3,000 operations at 50 A, 800 V DC. The test shall be performed on 3 samples with no failure. | 전기적 수명 50 A @800 VDC 3,000회, 시료 3개 고장 0 | S1, S3 |
| REQ_A_ELE_030 | The relay shall interrupt 1,000 A at 450 V DC once. Compliance shall be verified by test. | 차단 1,000 A @450 VDC 1회, 검증 방법: 시험 | S1 |
| REQ_A_ELE_040 | The relay shall carry a short-time current of 225 A for 2 min (35 mm² conductor, 85 °C ambient) with a temperature rise not exceeding 65 K. | 단시간 통전 225 A, 2분 (35 mm², 주위 85 ℃, 온도상승 65 K 이하) | S1 |

## 2. DVP&R (한국어, 10행)

| 시험 번호 | 요구 출처 | 시험 구분 | 시험항목 | 시험규격 | 시험조건 | 판정기준 | 시료수 | 결과 | 합·불 | 비고 |
|---|---|---|---|---|---|---|---|---|---|---|
| DV-01 | REQ_A_ENV_010 | 내환경성시험 | 저온보존시험 | ISO 16750-4:2023 / KS C IEC 60068-2-1 | -40 ℃에서 24시간 방치 후 상온에서 2시간 회복 | 시험 후 육안검사 시 파손 및 변형이 발생되지 않아야 하며, 절연저항과 동작 특성 조건을 만족하여야 한다 | 3 | 3개 모두 이상 없음. 절연저항 최소 520 MΩ | 합 |  |
| DV-02 | REQ_A_ENV_020 | 내환경성시험 | 온도사이클시험 | ISO 16750-4:2023 / KS C IEC 60068-2-14 | -40 ℃ ↔ +85 ℃, ISO 16750-4:2023 표 3의 유지·전환 시간 적용, 15사이클. 시험 후 동작 특성 확인 | 시험 후 육안검사 시 균열·변형이 없어야 하며, 동작 특성 조건을 만족하여야 한다 | 3 | 이상 없음 | 합 | 일정 단축으로 15사이클 적용 |
| DV-03 | REQ_A_ELE_010 | 기본성능시험 | 절연저항시험 | LS 사양(카탈로그) / 고객 규격 CTS-A-0001(가상) | HV-LV 간, HV-HV 간에 DC 1,000 V 인가 후 절연저항 측정 | 절연저항이 100 MΩ 이상이어야 한다 | 4 | 최소 610 MΩ | 합 |  |
| DV-04 | REQ_A_ELE_020 | 기본성능시험 | 내전압시험 | LS 사양(카탈로그) / 고객 규격 CTS-A-0001(가상) | HV-LV 간, HV-HV 간에 DC 4,250 V를 1분간 인가 | 절연 파괴가 없어야 하며 누설전류가 10 mA 이하이어야 한다 | 4 | 절연 파괴 없음, 누설전류 최대 8 µA | 합 | 시험기 사양상 직류로 시험(판정기준의 10 mA는 교류 기준을 그대로 옮김) |
| DV-05 | REQ_A_MECH_010 | 내환경성시험 | 진동시험(기능) | LS 사양(카탈로그) / KS C IEC 60068-2-6 | 릴레이 ON 상태에서 사인 소인 10~1,000 Hz, 1.0 G, 소인 속도 1 oct/min, Z축 방향 8시간, 시험 중 접점 개방 감시 | 시험 중 접점 개방(오동작)이 없어야 한다 | 3 | 접점 개방 검출 없음 | 합 | 장착 방향 기준 주 진동축(Z)만 시험 |
| DV-06 | REQ_A_MECH_020 | 내환경성시험 | 진동시험(내구) | LS 사양(카탈로그) / KS C IEC 60068-2-6 | 10~200 Hz를 10 Hz 단위 계단으로, 4.5 G, X·Y·Z 각 방향 4시간. 시험 후 절연저항·동작 특성 재측정 | 시험 후 육안검사 시 파손 및 변형이 발생되지 않아야 하며, 절연저항 100 MΩ 이상과 동작 특성 조건을 만족하여야 한다 | 3 | 이상 없음. 재측정 절연저항 최소 480 MΩ | 합 |  |
| DV-07 | REQ_A_MECH_030 | 내환경성시험 | 충격시험 | LS 사양(카탈로그) / KS C IEC 60068-2-27 | 반정현파 20 G 11 ms(ON 상태, 기능) / 50 G 9 ms(파괴), ±X·±Y·±Z 6방향 각 3회 | 기능 충격 중 접점 개방(오동작)이 없어야 하며, 파괴 충격 후 파손이 없어야 한다 | 3 | 이상 없음 | 합 |  |
| DV-08 | REQ_A_LIFE_010 | 수명평가시험 | 기계적 수명시험 | LS 사양(카탈로그) | 무부하로 개폐 200,000회 | 시험 후 동작 특성 조건을 만족하여야 하며 고장이 없어야 한다 | 3 | 200,000회 고장 없음 | 합 |  |
| DV-09 | REQ_A_LIFE_020 | 수명평가시험 | 전기적 수명시험 | LS 사양(카탈로그) / IEC 61810-1 (S3에 인용) | 주위 온도 23±5 ℃, 코일 전압 12 VDC, 저항 부하 50 A, DC 800 V에서 ON 1초 / OFF 9초로 개폐 3,000회 | 시험 중·후 고장이 없어야 하며 접점 전압강하 조건을 만족하여야 한다 | 2 | 2개 모두 3,000회 고장 없음 | 합 | 시료 수급 지연으로 2개 시험 |
| DV-10 | REQ_A_ELE_030 | 기본성능시험 | 차단성능 확인 | LS 사양(카탈로그) | 1,000 A, DC 450 V 차단 조건을 아크 해석(시뮬레이션)으로 확인 | 해석 결과 차단 후 재점호가 없어야 한다 | - | 해석 결과 차단 성공 | 합 | 시험 설비 일정으로 해석 보고서로 갈음 |

REQ_A_ELE_040(단시간 통전)에 대응하는 행은 일부러 넣지 않았다(누락).

## 3. 정답 (판정 기준서로 사람이 붙임)

| 요구 ID | 판정 | 이유 | 빠진 조건 | 짝 시험 | 갭 | 메모 |
|---|---|---|---|---|---|---|
| REQ_A_ENV_010 | 충족 | - | - | DV-01 | - | no |
| REQ_A_ENV_020 | 부분 검증 | 기준값 미달 | {key: cycles, uncovered: {min: 15, min_inclusive: false, max: 30, max_inclusive: true}, unit: count} | DV-02 | - | - |
| REQ_A_ELE_020 | 확인 필요 | 단위 변환 불가 | - | DV-04 | - | - |
| REQ_A_MECH_010 | 부분 검증 | 조건 일부 | {key: axes, missing_items: ["X", "Y"]}  (목록 조건 표기: 정답셋 모양 제안) | DV-05 | - | - |
| REQ_A_MECH_020 | 충족 | - | - | DV-06 | - | no |
| REQ_A_MECH_030 | 충족 | - | - | DV-07 | - | no |
| REQ_A_LIFE_010 | 충족 | - | - | DV-08 | - | no |
| REQ_A_LIFE_020 | 부분 검증 | 표본 수 부족 | {key: sample_size, uncovered: {min: 2, min_inclusive: false, max: 3, max_inclusive: true}, unit: count} | DV-09 | - | - |
| REQ_A_ELE_030 | 부분 검증 | 검증 방법 불일치 | - | DV-10 | - | - |
| REQ_A_ELE_040 | 누락 | - | - | (없음) | DV-09 | - |
| REQ_A_ELE_010 | 충족 | - | - | DV-03 | - | no |

충족 5 · 부분 검증 4(이유 4종 각 1) · 확인 필요 1 · 누락 1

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
