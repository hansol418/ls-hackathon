// 챗봇 화면의 순수 규칙(Spec-chatbot FR-413~415). 응답 모양과 한도는 docs/engine-api.md "업무 위키 챗봇"을 따른다.
export type ChatSource =
  | { kind: "requirement" | "test_item"; code: string }
  | { kind: "criterion"; standard: string; clause: string }
  | { kind: "history"; case_title: string; code: string };
export type ChatStep = { tool: string; input: Record<string, unknown> };
export type ChatReply = { answer: string; sources: ChatSource[]; steps: ChatStep[] };
export type ChatTurn = { role: "user" | "assistant"; content: string };

export const MAX_QUESTION = 2000; // 서버 한도(engine/usecases/chat.py MAX_QUESTION_CHARS)와 같다
export const MAX_HISTORY = 10; // 서버가 쓰는 앞선 대화 수와 같다

export function checkQuestion(text: string): { ok: true; question: string } | { ok: false; message: string } {
  const question = text.trim();
  if (!question) return { ok: false, message: "질문을 입력해 주세요." };
  if (question.length > MAX_QUESTION) {
    return { ok: false, message: `질문은 ${MAX_QUESTION}자까지 쓸 수 있어요. 지금 ${question.length}자예요. 줄여서 다시 보내 주세요.` };
  }
  return { ok: true, question };
}

const CASE_PATH = /^\/(?:reviews|cases)\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?:\/|$)/i;

// 챗봇은 검토 건 하나의 문서·판정으로 답한다. 실제 검토 건(DB 번호) 상세 화면에서만 그 번호를 알 수 있다.
export function caseIdFromPath(pathname: string | null): string | null {
  return CASE_PATH.exec(pathname ?? "")?.[1] ?? null;
}

export function sourceLabel(source: ChatSource): string {
  switch (source.kind) {
    case "requirement":
      return `요구 ${source.code}`;
    case "test_item":
      return `시험 ${source.code}`;
    case "criterion":
      return `기준표 ${source.standard} · ${source.clause}`;
    case "history":
      return `이전 건 「${source.case_title}」 ${source.code}`;
  }
}

const TOOL_NAMES: Record<string, string> = {
  search_documents: "문서 검색",
  lookup_requirement: "요구 조회",
  list_requirements: "판정 목록",
  lookup_test_item: "시험 조회",
  lookup_criteria: "기준표 조회",
  search_history: "이력 검색",
  explain_reason: "이유 설명",
};

export function stepLabel(step: ChatStep): string {
  const name = TOOL_NAMES[step.tool] ?? step.tool;
  const values = Object.values(step.input).filter((v) => typeof v === "string" && v.trim()).join(", ");
  return values ? `${name} · ${values}` : name;
}

// 서버는 대화를 이어 붙여 저장하지 않으므로 화면이 최근 대화를 들고 있다가 다음 질문에 실어 보낸다.
export function addTurns(history: ChatTurn[], question: string, answer: string): ChatTurn[] {
  const turns: ChatTurn[] = [...history, { role: "user", content: question }, { role: "assistant", content: answer }];
  return turns.slice(-MAX_HISTORY);
}

const text = (value: unknown): value is string => typeof value === "string";

function isSource(value: unknown): value is ChatSource {
  const s = value as Record<string, unknown> | null;
  if (!s || typeof s !== "object") return false;
  if (s.kind === "requirement" || s.kind === "test_item") return text(s.code);
  if (s.kind === "criterion") return text(s.standard) && text(s.clause);
  return s.kind === "history" && text(s.case_title) && text(s.code);
}

function isStep(value: unknown): value is ChatStep {
  const s = value as Record<string, unknown> | null;
  return !!s && typeof s === "object" && text(s.tool) && !!s.input && typeof s.input === "object";
}

export function parseReply(json: unknown): ChatReply | null {
  const r = json as Record<string, unknown> | null;
  if (!r || typeof r !== "object" || !text(r.answer)) return null;
  if (!Array.isArray(r.sources) || !r.sources.every(isSource) || !Array.isArray(r.steps) || !r.steps.every(isStep)) return null;
  return { answer: r.answer, sources: r.sources, steps: r.steps };
}

const STATUS_TEXT: Record<number, string> = {
  0: "엔진 서버에 연결하지 못했어요. 인터넷 연결을 확인하고 잠시 뒤 다시 질문해 주세요.",
  401: "로그인이 만료됐어요. 다시 로그인한 뒤 질문해 주세요.",
  404: "이 검토 건을 찾지 못했어요. 내 검토 건 화면에서 다시 열어 주세요.",
  429: "오늘 질문 한도를 다 썼어요. 내일 다시 물어 주세요.",
};

// 사용자에게 보이는 오류: 서버가 준 원인과 힌트가 있으면 그대로, 없으면 상태별로 무슨 일인지와 할 일.
export function errorText(status: number, body: unknown): string {
  const error = (body as { error?: { cause?: unknown; hint?: unknown } } | null)?.error;
  if (error && text(error.cause) && text(error.hint)) return `${error.cause.replace(/[.。]\s*$/, "")}. ${error.hint}`;
  return STATUS_TEXT[status] ?? "답을 가져오지 못했어요. 판정은 바뀌지 않았어요. 잠시 뒤 다시 질문해 주세요.";
}
