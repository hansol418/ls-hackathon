# 화면 레퍼런스 조사 (2026-11-24)

담당: 이원준(B). UJ·IA를 쓰기 전에 핵심 화면별로 실제 제품 사례를 모아 "우리 화면에 가져올 것"을 정리했다.

**조사 방식과 한계**
- 공식 문서, 제품 도움말, 디자인 시스템 문서를 검색해 읽었고, 화면 이미지는 직접 열어 보았다. 이미지는 저작권 때문에 저장소에 두지 않고 출처 링크만 적는다.
- 사례의 화면 내용은 각 제품의 **데모 데이터**다. 자동차 부품사의 실제 운영 화면이 아니다.
- "닮은 정도"와 "우리 화면 제안"은 조사자의 판단이다. 팀이 정한 결정이 아니다.
- 사용자 근거(인터뷰)가 없다. 지금의 제안은 경쟁 제품을 닮은 가설이고, 실제 경쟁 상대는 엑셀 DVP&R이다. 현직자 인터뷰에서 "지금 엑셀로 이걸 어떻게 하는지"를 확인한다.

## 0. 화면별 범위 제안

| 화면 | 제안 | 가장 닮은 사례 | 한 줄 방향 |
|---|---|---|---|
| 로그인 | 먼저 | Dust, Unkey | 이메일 + 비밀번호, 초대받은 사람만 |
| 홈 | 먼저 | Altium, AWS 작업 목록 | 숫자 카드 + 검토 건 목록 (차트 대신) |
| 문서 올리기 | 먼저 | eBay 업로드 영역 | 요구 / 시험 두 칸, 사전 검사, 구체적 오류 문구 |
| 대조 결과 + 근거 | 먼저 (핵심) | Docsie, codeBeamer, AWS 검토 화면, GovDash | 목록 + 오른쪽 패널(이유, 조건별 확인, 원문 위아래) |
| 확정·이력 | 먼저 | EigenPal, TRUSCA | 충족은 일괄 확정, 부분·누락·확인 필요는 이유를 보고 개별 확정 |
| 임원 현황 | 다음 | Katalon, Cloudflare | KPI 카드 5개 + 판정 분포 + 주간 추이, 읽기 전용(집계만) |
| 관리자(DB) | 최소만 먼저, 다음 단계 확장 | TRUSCA, Dust, Ataccama, Supabase | 구성원 + 감사 로그 먼저, 기준표 승인과 사용량은 뒤로, DB 상태는 Supabase 콘솔 링크 |
| 챗봇 | 다음 | Telerik | 근거 패널을 대조 결과와 같은 컴포넌트로 |
| 흐름 화면 | 후보 | SageMaker, EigenPal | 6단계 가로 한 줄 (실행 기록 DB 필요) |
| 요구 추출 확인 | 보류 | GovDash, AWS | 새 화면 대신 대조표에서 요구 추가·수정 |

이유: 화면이 10개라 혼자 다 만들기 어렵다. 핵심(대조 결과 + 근거, 확정, 업로드, 로그인, 홈)을 먼저 세우고 나머지는 뒤로 미룬다. "요구 추출 확인"은 요구가 잘못 뽑히는 위험은 크지만 새 화면은 범위를 늘리므로 대안을 둔다.

## 0-2. 역할 3분류와 첫 화면
사용자를 엔지니어 / 임원 / 관리자(DB) 세 가지로 나누고, 역할마다 첫 화면과 볼 수 있는 범위를 다르게 하는 안이다.

| 역할 | 하는 일 | 첫 화면 | 볼 수 있는 것 | 볼 수 없는 것 |
|---|---|---|---|---|
| 엔지니어 | 검토 건을 만들고 판정을 확인·확정 | 홈 | 내 검토 건 전부(원문, 판정 상세) | 남의 검토 건, 관리 화면, 전체 KPI |
| 임원 | 전체 현황을 읽기만 함 | 현황 | 전체 집계(KPI, 추이, 분포), 검토 건 목록(이름·상태·건수) | 원문, 판정 상세, 구성원·로그 |
| 관리자(DB) | 계정, 감사, 운영 관리 | 관리 | 감사 로그, 구성원·역할, 사용량·비용, 기준표 | 원문, 판정 상세 (내용이 아니라 이력과 ID만) |

- **지침(대부분 벤더 글):** 역할별 화면은 숫자를 다르게 만드는 게 아니라 먼저 보여 주는 것을 달리한다 [Journey Team](https://www.journeyteam.com/resources/blog/role-based-dashboards-10-dashboard-tiles-every-cfo-and-coo-should-have/). 하나의 데이터 모델 위에 역할마다 한 겹씩: 경영진은 스코어카드, 운영 담당은 드릴다운 [EPC Group](https://www.epcgroup.net/answers/executive-role-based-dashboards-okr-kpi-power-bi-2026). 이사회 / 경영진 / 담당자 / 감사 / 운영 대시보드를 같은 원본 기록 위에 따로 만든다 [SmartSuite GRC](https://www.smartsuite.com/grc-foundation/how-to-design-grc-dashboards-by-role-board-executive-owner-auditor-and-operator). 최상위 KPI는 5개 안팎 [Domo](https://www.domo.com/learn/article/operational-vs-executive-dashboards). 대시보드마다 접근 권한 [Sage Intacct](https://www-p04.intacct.com/ia/docs/en_GB/help_action/Reporting/Dashboards/dashboards-overview.htm), 분석가와 전체 권한 관리자 역할 분리 [ServiceNow](https://www.servicenow.com/docs/r/now-intelligence/r_PARoles.html).
- **우리 제안:** 역할은 한 사람에 하나, 로그인하면 역할에 맞는 첫 화면으로, 상단 메뉴도 역할마다 다르게. 권한은 화면만 숨기지 않고 서버와 DB에서 강제한다(한솔 님 Supabase): 엔지니어는 본인 행, 임원은 집계 전용 뷰만, 관리자는 감사·구성원·기준표 테이블. 직무 분리: 임원과 관리자는 문서 내용을 보지 않으므로 감사 로그에는 원문 대신 ID·해시를 남긴다. 임원의 "검토 건 수"와 엔지니어 홈의 합계는 같은 집계에서 나온다.
- **정할 것:** 임원이 검토 건 상세까지 볼 수 있어야 하는지(감사·고객 대응 때 필요할 수 있음, 기본안은 목록까지). 오류 조사를 위해 관리자가 판정 내용을 봐야 할 때의 방식(임시 접근 + 접근 기록). 역할 부여는 관리자가 초대할 때 정한다.

## 1. 로그인
- **사례:** Dust(이메일 하나 + Continue, 소셜 로그인, 가입 링크), Unkey(어두운 화면). [SaaSFrame](https://www.saasframe.io/patterns/login)
- **눈여겨볼 점:** 중앙 한 칸 카드, 입력을 이메일 하나로 시작해 단계를 줄인다. 주 버튼은 하나.
- **우리 제안:** 이메일 + 비밀번호 한 화면, 소셜 로그인 없음. "가입" 대신 "초대받은 이메일로만 가입할 수 있어요". 실패 문구는 무슨 일 + 해결 방법.
- **정할 것:** 로그인·가입 방식(이메일·비밀번호 / 매직 링크, 초대 전용). 한솔 님 Supabase와 협의.

## 2. 홈 (요약 + 검토 건 목록)
- **사례:** Altium Requirements(요구사항 표에 검증 방법·상태가 한 줄, 검증됨/부분/미검증 건수, 전체 건수, 최근 활동) [Altium 문서](https://www.altium.com/documentation/altium-365/requirements-portal/requirements-module/insights?version=7.2). Docsie 비교 머리 카드(숫자 3개와 상태 한 줄) [Docsie](https://www.docsie.io/compare/). AWS 작업 목록의 빈 상태(표 틀 유지 + 이유와 할 일 안내) [AWS 블로그](https://aws.amazon.com/blogs/machine-learning/process-multi-page-documents-with-human-review-using-amazon-bedrock-data-automation-and-amazon-sagemaker-ai).
- **빈 상태와 오류 상태는 구분한다:** [Dynatrace](https://developer.dynatrace.com/design/components/content/EmptyState/usage/), [Cloudscape](https://cloudscape.design/patterns/general/empty-states/), [NN/g](https://nngroup.com/articles/empty-state-interface-design). 위젯마다 빈 상태를 따로 둔다 [Emplifi](https://soul.emplifi.io/latest/patterns/patterns/empty-states-Q4JtHNtG).
- **우리 제안:** 위쪽에 판정 4종 합계 + 확정 대기를 숫자 카드로(누르면 목록으로). 파이·도넛 차트는 쓰지 않는다(디자인 규칙: 단순). 아래에 검토 건 목록. 빈 상태: "아직 검토 건이 없어요. + 새 검토 건으로 시작하세요", 오류 상태는 다른 문구·모양.

## 3. 문서 올리기
- **사례:** eBay 업로드 영역(지원 형식·크기를 영역 안에, 끌어다 놓기 + "파일 선택", 비활성 상태) [eBay](https://playbook.ebay.com/design-system/patterns/file-uploading). 지침: [PatternFly](https://patternfly.org/components/file-upload/multiple-file-upload/design-guidelines), [Visa](https://design.visa.com/patterns/file-upload/usage/), [Uploadcare(벤더 글)](https://uploadcare.com/blog/file-uploader-ux-best-practices/).
- **눈여겨볼 점:** 파일마다 대기/진행/완료 상태, 올리기 전 사전 검사, 구체적 오류 문구 + 다시 시도, 여러 파일 오류는 한꺼번에 목록, 끌어다 놓기와 클릭 둘 다.
- **우리 제안:** "요구 문서"와 "시험 문서" 두 영역. 파일 카드마다 ● 읽을 수 있음 / ▲ 일부 쪽 확인 필요 / ✖ 못 읽음 + 이유와 해결 방법. 오류가 남아 있으면 "대조 시작"을 비활성하고 이유를 안내.
- **정할 것:** 처리 시간과 읽기 실패 안내(엔진 협의).

## 4. 대조 결과와 근거 (핵심 화면)

### 4-1. 목록과 격자
- **사례:** Docsie "Baseline across documents"(문서 × 섹션 격자, ✓ 일치 / ≠ 차이 / ✗ 누락, 아래에 합계 줄, CSV 내보내기) [Docsie](https://www.docsie.io/compare/). codeBeamer Traceability Browser(요구 → 하위 요구 → 시험 3단 열, 열 머리에 건수, 연결 없음 "--", 변경 후 "SUSPECTED" 배지, Export to Office) [PTC 가이드](https://support.ptc.com/help/codebeamer/r2.1/en/codebeamer/user_guide/9925267.html). Altium(검증 상태 3칸). MATLAB Simulink Requirements("Highlight Missing Links") [MathWorks](https://www.mathworks.com/help/slrequirements/ug/track-requirement-links-with-a-traceability-matrix.html).
- **한계:** 모두 연결 유무 중심이다. 요구의 조건을 다 덮었는지는 보여 주지 못한다(우리 차별점).
- **우리 제안:** 판정에 기호 + 색 + 글자(✓ 충족 / ≠ 부분 / ✗ 누락 / ? 확인 필요). 필터 칩에 건수(전체 55 · 충족 41 · 부분 6 · 누락 3 · 확인 필요 5). 목록 아래에 분류별 부분·누락 합계. 연결이 없을 때 "시험 기록 없음"을 눈에 띄게. 사양서 Rev가 바뀐 뒤 이미 확정한 판정에 "재검토 필요" 배지(codeBeamer SUSPECTED 방식, 정현 님의 "개정 미반영"과 연결). 세로 목록(문서 쌍 하나 × 요구 수십 개).
- **실제 사용처(벤더 자료):** PTC가 codeBeamer를 ASPICE·ISO 26262 지원으로 소개한다. Polarion은 Küster Automotive 사례에서 Automotive SPICE Level 2 준수를 쉽게 달성했다고 한다 [케이스 스터디](https://resources.sw.siemens.com/en-US/case-study-kuster-automotive). 직접 확인한 것은 아니다.

### 4-2. 조건별 확인과 이유
- **사례:** Docsie requirements check(종합 요약 한 줄, 필터 칩에 건수, 왼쪽 "1/3 met" + Pass/Below, 오른쪽 AI 평가와 "기대 항목 3개 중 2개 충족" + 항목별 근거 인용). Docsie Content Comparison(항목별 열 나란히 + 핵심 차이 + 영향, 자료가 없는 칸은 "No aligned material").
- **우리 제안:** 오른쪽 패널 순서: 판정 → 이유 한 문장 → "조건 3개 중 2개 충족" → 조건별 ✓/✗ → 각 조건의 근거 원문 → 처리 버튼. 점수 원형 차트와 가중 점수는 쓰지 않는다.
- **주의:** 조건을 AI가 잘못 쪼개면 정확해 보이는 오답이 된다. 쪼갠 결과를 사용자가 고칠 수 있어야 한다.

### 4-3. 근거 원문
- **사례:** GovDash(원문에서 해당 문장만 강조 + 화살표, 문장 목록에 문서 칩·쪽·줄 번호) [GovDash 도움말](https://support.govdash.com/docs/compliance-matrix-and-review-mode). AWS Document Field Review Tool(왼쪽 쪽 썸네일 + 확인할 항목 수 배지, 가운데 원본, 오른쪽 항목·확신도·"Highlight on Image"). Docupath 이중 패널 [Docupath](https://intercom.help/docupath/en/articles/15810167-using-the-dual-pane-review-screen)(이미지 없음, 설명만). 번역 도구(CAT)는 문장 단위로 원문과 번역문을 나란히 놓고, 한쪽에 마우스를 올리면 대응 문장을 강조한다는 제안이 있다 [DEV 글](https://dev.to/alphashark/building-a-translation-interface-that-does-not-lose-context-7cb).
- **우리 제안:** 항목마다 "원문에서 보기"(쪽 이동 + 문장 강조). 왼쪽에 쪽 썸네일 + "확인 필요 n개" 배지(문서가 길 때). 영어 요구와 한국어 시험 원문은 오른쪽 좁은 패널에서 위아래로 쌓고, 넓은 화면에서는 좌우도 가능하게. "값이 비어 있음"은 '확인 필요', "시험 기록 없음"은 '누락'으로 구분(`how-we-build.md` 규칙).
- **정할 것:** 원문 위치 강조는 PDF 좌표, Excel 셀 위치를 엔진이 줘야 해서 비용이 큰 기능이다. 처음에는 쪽 번호 이동까지만 할지. 영어 요구 원문 옆에 번역을 같이 보여 줄지(번역 방식 보류 결정과 함께).

### 4-4. 요구 추출 확인 (보류)
- **사례:** GovDash Shred Checklist(문서를 문장 단위로 쪼갠 Section / Content / Notes 목록).
- **판단:** 새 화면은 범위를 늘린다. 대안으로 대조 결과 목록에서 요구 추가·수정·삭제를 하게 하고, 상단에 "AI가 요구 55개를 뽑았어요"를 보여 준다.

## 5. 확정과 이력
- **사례:** EigenPal 실행 상세(출력에 검토 전 표시와 좋아요/싫어요, 메모 "무엇이 틀렸나요?", "Save as an example", 단계별 소요 시간) [SaaSFrame](https://www.saasframe.io/patterns/audit-log). 승인 흐름 지침(대부분 벤더 글): 검토한 버전에 승인이 붙고, 누가·언제·무엇을 했는지 기록, 단계가 너무 많으면 승인 대기열만 늘어난다 [Velt](https://velt.dev/blog/adding-review-states-to-your-app), [Velt](https://velt.dev/blog/designing-human-in-the-loop-workflows-ai-products).
- **우리 제안:** 충족 항목은 일괄 확정, 부분·누락·확인 필요는 이유를 본 뒤 개별 확정(한 번 클릭으로 대충 승인하는 것을 막기 위해). 틀린 판정을 고칠 때 메모를 받고, 고친 값은 AI 원본과 따로 저장. 이력은 시간순 타임라인(AI가 한 일과 사람이 한 일을 구분). 확정하기는 한 번 더 확인.
- **정할 것:** 확정 후 되돌리기, 이력에 남길 항목.

## 6. 임원 현황 (KPI) (다음)
임원이 전체 상황을 읽기만 하는 화면이다. 새 데이터를 만드는 화면이 아니라 이미 있는 판정·확정 기록을 집계해서 보여 주므로 구현이 가볍다.
- **사례:** Katalon Requirements Coverage Analysis(위에 기간·간격 선택, 새로고침·내보내기·AI Briefing·공유, 왼쪽 주간 추이, 오른쪽 상태별 요약 Fully / Partially / Not Covered와 건수·퍼센트, 아래 요구사항 표) [Katalon 문서](https://docs.katalon.com/katalon-platform/analyze/reports/requirement-test-coverage-report). Cloudflare Traffic overview(큰 숫자 + 증감% + 작은 추이선 카드 4개, 아래 추이 차트, 기간 선택·새로고침·인쇄·링크 복사)와 카드별 빈 상태("No data") [SaaSFrame](https://www.saasframe.io/patterns/dashboard).
- **눈여겨볼 점:** 요약 카드 → 추이 → 목록 순서. Katalon의 3단계 상태가 우리 충족 / 부분 / 누락과 같은 구조. 카드마다 증감 표시와 빈 상태. 지침: KPI는 3~5개, 목표와 연결, 색은 아껴서, 한눈에 + 필요할 때 드릴다운 [Domo](https://www.domo.com/learn/article/operational-vs-executive-dashboards), [TechTarget](https://www.techtarget.com/data-technologies/tip/10-dashboard-design-principles-and-best-practices), [Qlik](https://qlik.com/us/dashboard-examples/kpi-dashboards).
- **우리 제안:** 맨 위 KPI 카드 5개, 그 아래 판정 분포 막대(충족 / 부분 / 누락 / 확인 필요)와 주간 추이, 맨 아래 검토 건 목록(이름, 상태, 건수만, 행을 눌러도 원문·판정 상세는 열리지 않음). 기간 선택(7일 / 30일 / 분기), 새로고침, 내보내기, 링크 복사. 카드마다 빈 상태. 증감은 ▲▼와 글자로 쓰고, 좋고 나쁨의 색은 KPI마다 방향이 달라서 조심한다. 파이·도넛은 쓰지 않는다.

| KPI | 뜻 | 계산 | 주의 |
|---|---|---|---|
| 처리한 검토 건 | 이번 기간에 끝낸 건수와 진행 중 건수 | 검토 건 상태 | - |
| 잡아낸 문제 | 사람이 확정한 부분 + 누락 건수 | 확정된 판정 | 핵심 가치. "재시험 비용 절감"으로 바로 바꾸면 근거가 없다 |
| 건당 평균 검토 시간 | 문서를 올린 때부터 확정까지 | 시각 기록 | 단축률(%)은 기준선이 있어야 말할 수 있다. 지금은 평균 시간만 |
| 확정 대기 적체 | 대기 건수와 가장 오래된 건의 경과일 | 검토 건 상태 | 줄어드는 게 좋은 지표 |
| AI 판정 수정률 | AI 판정을 사람이 고친 비율 | 이력(AI 원본 vs 사람) | 낮다고 항상 좋은 것은 아니다 |

- 정답셋 점수(재현율, F1)는 팀의 채점 결과라서 임원용 KPI가 아니라 개발 단계 지표다. 임원 화면에는 넣지 않고 발표 자료에서 보여 주는 편이 낫다(제안).
- **정할 것:** KPI 5개 확정과 "건당 검토 시간"의 기준선. 임원이 목록에서 상세로 들어갈 수 있는지. "AI Briefing" 같은 요약 글(선택, 후순위).

## 7. 관리자(DB)
DB 관리자가 쓰는 화면이다. 감사 로그, 구성원·역할, (후순위) 사용량·비용, 기준표를 맡고, DB 상태와 백업은 Supabase 콘솔 링크로 대신한다. 관리 화면을 구성원·권한 / 기준 데이터 / 감사 로그로 나누는 서비스가 많았다.

### 7-1. 구성원과 권한
- **사례:** Dust People & Security(구성원 표 이름/이메일/역할, 초대 버튼, 탭 Members/Invitations), 초대 옆 패널(이메일 여러 개 + 역할을 같은 단계에서, 역할 설명), 역할 카드 초대 창 [SaaSFrame](https://www.saasframe.io/patterns/roles-permissions). AWS Workers(초대 버튼이 위와 빈 표 가운데 두 곳). 지침: [Microsoft Entra](https://learn.microsoft.com/en-us/entra/permissions-management/product-define-permission-levels), [Enigma](https://documentation.enigma.com/console/team-management), [Strapi](https://docs.strapi.io/cms/features/rbac), [SaaS UI](https://saasui.design/blog/saas-permissions-roles-ux-patterns). 기본 권한은 최소, 가장 높은 역할은 잠금, 서버에서 강제.
- **우리 제안:** 역할 2개로 시작: 엔지니어(내 검토 건을 만들고 확정) / 관리자(구성원, 기준표). 범위는 역할과 따로 생각하고 엔지니어는 내 검토 건만 본다. 구성원 표 + 초대(이메일, 역할 카드). 빈 상태에서도 "구성원 초대" 버튼.

### 7-2. 판정 기준표 관리 (초안 → 검토 → 게시)
- **사례:** Ataccama 기준 데이터 표(행에 "New" 상태, 도구 줄: 검토 요청 / 지금 게시 / 변경 취소 / 일괄 수정 / 비교·병합 / 삭제), "검토 요청" 창(작업 이름, 검토자, 우선순위, 설명 필수) [Ataccama 문서](https://docs.ataccama.com/ataccama-one-agentic/latest/reference-data/publish-approve-reference-data.html). Informatica·IBM도 초안 → 승인 → 활성 구조 [Informatica](https://docs.informatica.com/master-data-management-cloud/reference-360-saas/current-version/reference-360/introducing-reference-360/key-concepts/versions.html), [IBM](https://www.ibm.com/docs/en/DSXDOC/wsj/governance/artifact-versioning.html). SimplerQMS 문서 수명주기(초안 → 검토 → 승인 → 배포 → 효력 발생 → 폐기)와 문서 유형별 규칙 표 [SimplerQMS](https://simplerqms.com/knowledge-base/managing-quality-documents-new-interface/). 품질 문서 지침: 승인과 적용일은 다르고 옛 버전은 폐기해야 한다.
- **가져오기 패턴(벤더 글):** 미리보기 → 검증 → 반영, 오류 행을 표시하고 그 자리에서 고치기 [AppMaster](https://appmaster.io/blog/safe-bulk-imports-preview-validate-commit), [Twenty](https://docs.twenty.com/user-guide/data-migration/capabilities/error-handling).
- **우리 제안(단계별):** 1단계(MVP)는 기준표를 읽기 전용으로 보여 주기(이름, 버전, 승인자, 적용일). 값은 정현 님이 엑셀로 정리해 시드로 넣는다. 2단계는 엑셀 업로드 → 미리보기(오류 행) → 검토 요청 → 승인 → 게시. 기준표 버전이 바뀌면 그 값을 쓴 확정 판정에 "재검토 필요" 배지. 기준표 승인자를 관리자와 분리할지 정한다.

### 7-3. 감사 로그 (후순위)
- **사례:** TRUSCA(필터: 사용자 / 대상 표 / 행동 / 기간 / 변경 내용 검색, 열: 시각·사용자·대상·행동, Export CSV, 행을 누르면 오른쪽에 변경 내용(Diff), 개인정보는 해시 안내) [TRUSCA 가이드](https://trustedoss.github.io/trusca/docs/admin-guide/audit-log). 지침: 정확한 시각과 시간대 일관성, 필터 결과 그대로 내보내기 [SaaS UI](https://www.saasui.design/blog/saas-activity-feed-audit-log-ux-patterns).
- **우리 제안:** 5번 확정·이력의 타임라인과 같은 데이터를 쓰고 관리자가 전체를 필터로 본다. MVP에는 필요 없다.

### 7-4. 사용량·비용 (후순위)
- **사례:** OpenObserve LLM Cost Monitoring(탭 Cost Overview / Tool Monitoring, 숫자 카드 4개: 총 비용·입력 토큰·출력 토큰·호출 수, 일별 비용, 모델별 비용·토큰, 기간 선택·새로고침·다운로드·공유) [OpenObserve](https://openobserve.ai/blog/llm-cost-monitoring/). 지침(벤더 글): 사용자별로 보려면 요청마다 사용자 ID를 기록 [Traceloop](https://traceloop.com/blog/from-bills-to-budgets-how-to-track-llm-token-usage-and-cost-per-user), 사용자별 표에 토큰·비용·한도 대비 %·남은 예산, 50% / 90% / 100% 단계 경고와 급증 감지 [Sentry](https://sentry.io/cookbook/monitor-ai-agent-spend-with-dashboards-and-alerts/), 비용은 요청마다 실제 토큰 수로 계산 [Langfuse](https://langfuse.com/resources/engineering/llm-cost-management).
- **우리 제안:** MVP에는 넣지 않는다. 넣는다면 카드 3개(이번 달 비용, 호출 수, 토큰) + 일별 추이 + 사용자별 표(비용, 한도 대비 %). 한도 경고와 차단은 엔진 쪽 기능이라 한솔 님과 협의한다.
- **충돌 주의:** 결정 #11은 "관리자 화면에서 운영 모니터링은 제외"이다. 사용량·비용은 개발용 성격이 강해서 LLM 제공사 콘솔로 대신해도 된다.

### 7-5. DB 상태와 백업: 우리 앱에서 만들지 않고 연결만 (제안)
- **사례:** Supabase Reports(Database / Auth / Storage / Realtime / API 보고서, Disk Size 차트에 현재 값 + 구성별 분해 + "90% – Disk resize threshold" 기준선, 연결 수 추이)와 Backups(예약 백업, 특정 시점 복구, 새 프로젝트로 복원) [Supabase Reports](https://supabase.com/docs/guides/telemetry/reports), [블로그](https://supabase.com/blog/supabase-reports-and-metrics). 플랜에 따라 기능과 백업 보관 기간이 다르고 일부 자료는 오래된 글이라 최신 문서 확인이 필요하다.
- **우리 제안:** DB 상태와 백업은 이미 제공되는 기능이라 우리 앱에서 다시 만들지 않는다. 관리 메뉴에 "DB 콘솔 열기"(Supabase) 링크만 두고 관리자에게만 보여 준다. 앱의 관리 화면은 앱 안의 데이터(감사 로그, 구성원, 기준표)만 맡는다.

### 7-6. 정할 것
- 관리자 화면이 꼭 필요한지(구성원을 Supabase 화면에서 직접 관리하면 1단계에서는 생략 가능).
- 결정 #11("기준·프롬프트 갱신 같은 운영 기능은 제외")과 기준표 업로드·승인이 부딪히는지.
- 역할 개수, 기준표 승인자 분리 여부.

## 8. 챗봇의 출처 칩 (다음)
- **사례:** Telerik 인용 컴포넌트(칩: 아이콘 + 이름 + "+5", 카드: 1/6 + 이전·다음, 제목, 주소, 요약) [Telerik](https://www.telerik.com/design-system/docs/components/citation/). 패널은 답변 전체의 출처 비교에, 인라인은 특정 문장 확인에 [SaaSFrame](https://www.saasframe.io/patterns/citations-sources). 출처 표시 방식 비교 연구 [arXiv 2512.12207](https://arxiv.org/html/2512.12207).
- **우리 제안:** 칩 "[사양서 Rev.B 3.2절 +1]", 카드에 문서·쪽·문장 미리보기, 누르면 4-3의 근거 패널을 연다(같은 컴포넌트). 근거가 없으면 "찾을 수 없어요". 챗봇은 판정을 바꾸지 못한다는 점을 화면에서도 드러낸다.

## 9. 흐름 화면 (후보)
- **사례:** Amazon SageMaker 실행 그래프(위에 상태 / 시작 시각 / 걸린 시간, 노드 상태 점, 오른쪽 Input / Output / Logs / Information 탭) [AWS](https://docs.aws.amazon.com/sagemaker/latest/dg/pipelines-studio-view-execution.html). ServiceNow(초록·회색·노랑·빨강 상태 색) [ServiceNow](https://www.servicenow.com/docs/bundle/yokohama-it-service-management/page/product/enterprise-dev-ops/concept/dev-ops-pipeline-ui.html). Kubeflow(노드 상태 아이콘) [Kubeflow](https://www.kubeflow.org/docs/components/pipelines/concepts/graph/). Buildkite("Go to failure") [Buildkite](https://buildkite.com/blog/visualize-your-ci-cd-pipeline-on-a-canvas).
- **우리 제안:** 6단계를 가로 한 줄 노드로, 위에 상태 / 시작 시각 / 걸린 시간. 줌·미니맵·검색은 필요 없다. 실패는 빨강 + 아이콘 + 이유 글. 노드 상세는 입력 문서 / 출력(조각·판정 수) / 로그(오류).
- **정할 것:** 채택 여부(실행 기록을 DB에 저장해야 해서 엔진 협의 필요).

## 10. Excel 내보내기
- DVP&R는 계획(Plan)과 보고(Report) 두 구역으로 나뉘고, 양식은 회사마다 다르지만 핵심 정보는 비슷하다 [ReliaSoft](https://help.reliasoft.com/xfmea_rcm21/content/dvpr_tab.htm), [Quality-One](https://quality-one.com/dvpr/). 일반적인 열은 시험 설명, 합격 기준, 담당, 일정, 결과다(회사마다 다름).
- 우리 제안: 위 열에 판정, 이유, 근거 위치 열을 더하고, 양식 머리에 Rev와 날짜를 넣는다. 정현 님의 "DVP&R 칸 구성"을 받으면 그대로 맞춘다.

## 11. 정해야 할 것 모음
- MVP 범위(0번 표), 관리자 1단계를 둘지
- 영어 요구와 한국어 시험 원문 표시, 원문 위치 강조를 어디까지
- "개정 미반영" / "재검토 필요" 판정 추가 여부
- 확정 후 되돌리기, 일괄 확정 방식, 이력 항목
- 로그인·가입 방식, 역할 개수, 기준표 승인자 분리
- 흐름 화면 채택 여부, 처리 시간과 읽기 실패 안내(엔진)
- 역할 3분류와 권한 범위: 임원이 검토 건 상세까지 볼 수 있는지, 관리자가 판정 내용을 봐야 할 때 어떻게 할지
- 임원 KPI 5개 확정과 "건당 검토 시간"의 기준선
- 사용량·비용 화면을 둘지, DB 상태·백업은 Supabase 콘솔 링크로 대신할지
- 프론트 스택(화면 담당이 제안), 화면이 엔진에 요구하는 데이터 목록(한솔 님 Spec)

## 12. 이 조사의 한계
- 사용자 근거(인터뷰)가 없다. 가설이다.
- 자동차 부품사의 실제 운영 화면은 하나도 없다. codeBeamer는 공식 문서의 데모 화면이고, Polarion은 케이스 스터디만 확인했다.
- 벤더 문서의 가장 좋은 상태이고, 사용성 평가(속도, 오류)가 없다.
- 글 설명으로만 확인한 것(권한 표, 업로드, 번역 도구, 가져오기 패턴)은 대부분 벤더 글이다.
- 임원 KPI와 사용량·비용 사례는 일반 SaaS와 테스트 도구의 화면이다. 임원이 실제로 무엇을 보고 싶어 하는지는 확인하지 못했다. KPI 안의 숫자는 모두 가상이다.
- Supabase 보고서·백업 설명은 일부가 오래된 글이라 플랜별 기능은 최신 문서로 확인해야 한다.
- 이미지나 설명을 얻지 못한 곳: Tableau, Sentry 화면, Jama Trace View, Micro Focus ALM, Docupath, Thomson Reuters, iManage, Adobe, Polarion 화면, translate5·memoQ, Informatica.

## 11. 화면 디자인 개편 레퍼런스 (2026-11-25 추가)

- **사례:** Dribbble "RealEstate Pro - Property Management Dashboard UI/UX Design"(<https://dribbble.com/shots/26985439-RealEstate-Pro-Property-Management-Dashboard-UI-UX-Design>). 데모 시안이고 우리 제품과 무관하다. 화면 이미지는 저장소에 두지 않는다.
- **가져온 것:** 흰 왼쪽 메뉴(묶음 제목, 연한 선택 줄), 위쪽 검색과 사용자, 옅은 바탕 위의 흰 카드, 숫자 카드(작은 이름 · 아이콘 칸 · 큰 숫자), 부드러운 곡선 추이와 최고점 말풍선, 범례 막대가 붙은 도넛, 카드형 목록, 청록 계열 강조색.
- **바꾼 것:** 부동산 용어 대신 판정 4종(충족·부분 검증·누락·확인 필요)에 색을 쓰고, 강조색은 청록 하나로 줄였다. 상태는 색만으로 구분하지 않고 글자와 아이콘을 함께 둔다.
- 한계: 선택은 조사자의 판단이고 연구원에게 보여 본 것이 아니다. 반영 결과는 `docs/design.md` 2판.
