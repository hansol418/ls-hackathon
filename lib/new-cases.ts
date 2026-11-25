import type { ReviewCase } from "./types";

// 예시 화면에서 새로 만든 검토 건을 이 브라우저에만 저장한다(localStorage). 서버·DB에는 아무것도 보내지 않는다.
// 실제 연결 때 이 파일은 Supabase `review_cases` 읽기·쓰기로 바뀐다.
const KEY = "demo-new-cases";

export interface StoredCase {
  item: ReviewCase;
  analyzed: boolean; // 예시 분석을 마쳤는지
}

export const NEW_CASE_PREFIX = "rc-new-";

export function loadNewCases(): StoredCase[] {
  try {
    const raw = window.localStorage.getItem(KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? (parsed as StoredCase[]) : [];
  } catch {
    return []; // 저장소를 못 쓰거나 값이 깨졌으면 비어 있는 것으로 본다
  }
}

function persist(list: StoredCase[]) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    /* 저장하지 못해도 이번 화면은 동작한다 */
  }
}

export function addNewCase(item: ReviewCase) {
  persist([{ item, analyzed: false }, ...loadNewCases()]);
}

export function markAnalyzed(id: string, counts: ReviewCase["counts"]) {
  persist(
    loadNewCases().map((stored) =>
      stored.item.id === id ? { analyzed: true, item: { ...stored.item, counts } } : stored,
    ),
  );
}

export function newCaseId(): string {
  return `${NEW_CASE_PREFIX}${Date.now().toString(36)}`;
}
