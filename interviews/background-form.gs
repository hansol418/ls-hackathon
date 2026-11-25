/**
 * 인터뷰이 배경 조사 구글 폼 생성 스크립트
 * 인터뷰 질문지에서 다룰 업무 내용은 넣지 않고, 회사와 직무·경력 배경만 묻는다.
 *
 * 사용법
 * 1. https://script.google.com 에서 [새 프로젝트]를 만든다.
 * 2. 기본 코드를 모두 지우고 이 파일 내용을 붙여 넣는다.
 * 3. 위쪽 함수 선택이 createBackgroundForm 인지 확인하고 [실행]을 누른다.
 * 4. 처음 한 번은 구글 계정 권한 승인 창이 뜬다. 본인 계정으로 허용한다.
 * 5. 실행이 끝나면 [실행 로그]에 응답용 링크, 편집용 링크, 응답 시트 링크가 나온다.
 *    응답용 링크만 인터뷰이에게 보낸다.
 */
function createBackgroundForm() {
  var form = FormApp.create('인터뷰 사전 배경 조사');

  form.setDescription(
    '안녕하세요. 인터뷰에 응해 주셔서 감사합니다.\n\n' +
    '인터뷰 전에 응답해 주신 분의 회사와 직무 배경을 먼저 여쭙니다. ' +
    '인터뷰 질문을 응답자분께 맞게 준비하는 데 씁니다.\n\n' +
    '■ 서술형 문항은 최대한 상세하게 적어 주세요. 적어 주신 내용이 서비스 기획에 좋은 인사이트가 됩니다.\n' +
    '■ 응답은 팀 안에서만 보며, 회사명과 수치는 결과물에서 익명으로 처리합니다.\n' +
    '■ 공개하기 어려운 내용은 대략적으로 적거나 비워 두셔도 됩니다.\n\n' +
    '예상 소요 시간: 약 5~10분'
  );
  form.setProgressBar(true);
  form.setCollectEmail(false);
  form.setAllowResponseEdits(true);
  form.setConfirmationMessage(
    '응답해 주셔서 감사합니다. 적어 주신 내용을 바탕으로 인터뷰 질문을 준비하겠습니다.\n' +
    '응답 후에도 수정이 필요하면 제출 확인 화면의 [응답 수정] 링크를 이용해 주세요.'
  );

  // ── 1. 회사 ─────────────────────────────────────────
  form.addPageBreakItem()
    .setTitle('1. 회사')
    .setHelpText('다니고 계신 회사에 대해 여쭙니다.');

  form.addTextItem()
    .setTitle('이름')
    .setRequired(true);

  form.addTextItem()
    .setTitle('회사명')
    .setHelpText('공개가 어려우면 "중견 자동차 부품사"처럼 업종과 규모만 적어 주셔도 됩니다.')
    .setRequired(true);

  form.addParagraphTextItem()
    .setTitle('회사가 무엇을 만들어 누구에게 파는지 자유롭게 설명해 주세요.')
    .setHelpText('주요 제품, 주요 고객사, 내수와 수출 비중 등을 아는 만큼 적어 주세요.\n' +
      '예) 냉장고용 컴프레서 부품을 만들어 국내 가전 대기업 두 곳에 납품합니다. 매출의 30% 정도는 베트남 공장으로 수출합니다.');

  form.addParagraphTextItem()
    .setTitle('회사 규모를 적어 주세요.')
    .setHelpText('직원 수, 공장·사업장 수, 대략적인 매출 규모 중 아는 만큼 적어 주세요.\n' +
      '예) 직원 약 400명, 국내 공장 2곳과 중국 공장 1곳');

  // ── 2. 직무와 경력 ──────────────────────────────────
  form.addPageBreakItem()
    .setTitle('2. 직무와 경력')
    .setHelpText('지금 맡고 계신 역할과 지나온 경력을 여쭙니다.');

  form.addTextItem()
    .setTitle('소속 부서, 직무, 직급')
    .setHelpText('예) 구매팀 / 해외 구매 담당 / 대리')
    .setRequired(true);

  form.addParagraphTextItem()
    .setTitle('현 회사 근무 기간과 총 경력을 적어 주세요.')
    .setHelpText('이전 회사나 다른 직무 경험이 있다면 함께 적어 주세요.\n' +
      '예) 현 회사 3년 차, 총 경력 5년. 이전 회사에서는 생산관리 2년');

  // ── 응답 시트 연결 ──────────────────────────────────
  var sheet = SpreadsheetApp.create('인터뷰 사전 배경 조사 (응답)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, sheet.getId());

  Logger.log('응답용 링크 (인터뷰이에게 보낼 링크): ' + form.getPublishedUrl());
  Logger.log('편집용 링크 (팀 내부용): ' + form.getEditUrl());
  Logger.log('응답 시트 링크: ' + sheet.getUrl());
}
