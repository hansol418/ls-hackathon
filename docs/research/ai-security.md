# 조사: 사내 문서를 외부 AI로 보낼 때의 보안 쟁점 (2026-11-24)

배경: 효성전기 RFQ 자동 검토 PoC는 사내 기술 문서를 외부 AI API로 보내는 데 대한 우려(학습·유출)와 문서중앙화 반출 승인 때문에 전사로 확산되지 못했다. 이 문서는 "그때와 지금 무엇이 달라졌는가"의 근거를 모은다. 공개 자료 기준이며, 발표 전에 원문을 다시 확인한다.

## 그때 막혔던 이유
- 입력이 모델 학습에 쓰이거나 해외 서버에 보관될 수 있다는 우려.
- 2023년 삼성전자 소스코드 유출 이후, 대기업은 외부 생성형 AI 차단을 기본값으로 둠. [뉴시스](https://mobile.newsis.com/view/NISX20230502_0002288053)
- 국정원 「챗GPT 등 생성형 AI 활용 보안 가이드라인」(2023.6): 민감정보 입력 자제, 서비스의 보관·삭제 정책 확인. 이후 「AI 보안 가이드북」으로 개정. [CIO](https://www.cio.com/article/4103809/)
- 국가핵심기술의 국외 이전 우려. 국가핵심기술은 온프레미스, 일반 업무는 클라우드로 나누는 하이브리드 전략이 거론됨. [서울대 국가미래전략원](https://ifs.snu.ac.kr/clusterfile/470/47_국가미래전략원_한국%20제조업의%20AI%20전환과%20데이터%20소버린티.pdf)
- 문서중앙화·DRM: 암호화가 파일에 붙어 있어 복호화 권한이 없는 프로그램은 문서를 읽지 못함. 반출할 때는 담당자 승인이 필요함.
- 전력기기 기술이 국가핵심기술에 해당하는지는 확인하지 못함(추정).

## 지금 달라진 점
- **Anthropic 상업 약관:** 고객 콘텐츠로 학습하지 않음. ZDR(무보관)은 조직 단위로 신청해야 함. Files API·Batch는 ZDR 대상이 아님. [Commercial Terms](https://www.anthropic.com/legal/commercial-terms), [API and data retention](https://platform.claude.com/docs/en/build-with-claude/api-and-data-retention)
  - 보관 기간 서술이 문서마다 다르다. 발표에는 보수적으로 "최대 30일"을 쓴다. [Privacy Center](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organizations-data)
- **AWS Bedrock:** 프롬프트와 응답을 저장·학습하지 않고 모델 제공사와 공유하지 않음. [Data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)
  - 서울 리전 안에서 Claude를 처리할 수 있다(in-region). 검색 요약으로만 확인했고 블로그 본문은 미확인. [AWS 블로그](https://aws.amazon.com/blogs/machine-learning/introducing-anthropic-models-on-amazon-bedrock-for-in-region-inference-in-seoul-and-singapore/)
- **사내 AI 게이트웨이·DLP:** 파수 AI-R DLP, 아이티센 에이전트고 가드, 안랩 시큐어브리지. [바이라인](https://byline.network/2026/09/1-1464/)
- **문서중앙화·DRM 업체의 AI 연동:**
  - 사이버다임 AI 어시스턴트: 권한을 유지하는 RAG. [바이라인](https://byline.network/2025/10/28-531/)
  - 파수 랩소디 코어: DRM 접근권한(ACL)을 유지함. [디지털데일리](https://www.ddaily.co.kr/page/view/2026070910164899227)
- **온프레미스 모델:** 포스코 사례, LG EXAONE 구축형. [바이라인](https://byline.network/2026/11/1113-10/)

## 데모에서 보여 줄 수 있는 보안 장치 (설계 제안, 채택하지 않음)
> 2026-11-24 결정: 아래 장치는 만들지 않는다. 보안은 발표 한 장(학습 안 함, 무보관, 국내 리전)과 앱의 기본 위생(로그인, 내 데이터만 보기, 확정 이력)으로 답한다. [discussion-log.md](../discussion-log.md) 17번 참고.

1. 게이트웨이 한 곳 경유 + 마스킹(이름·도면번호·고객사명), 마스킹 전후 화면
2. 문서 등급별 라우팅: 대외비 이상은 로컬 모델로 보내거나 차단
3. 감사 로그: 누가·언제·어떤 문서 ID로 질의했는지 기록, 원문 대신 해시 저장
4. 권한 상속형 검색: 권한 밖 문서는 결과에서 아예 제외
5. 운영 배포 경로 설정표: Bedrock 서울 리전 + PrivateLink + 무보관

## 확인하지 못한 것
- 넷아이디·소프트캠프의 AI 연동 자료, 반출 승인 워크플로를 AI와 통합한 공개 사례
- Vertex AI에서 최신 Claude를 서울 리전으로 처리하는지 여부
