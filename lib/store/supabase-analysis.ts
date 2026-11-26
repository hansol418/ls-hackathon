"use client";

// 문서 올리기·분석 요청·결과물 받기(docs/engine-api.md 순서 3~5, 결과물). 엔진 API는 로그인 토큰을 붙여 부른다.
import { errorText } from "../chatbot/chat-rules";
import { currentAccessToken } from "../supabase-browser";
import { db, fail, type Me } from "./supabase-cases";

async function sha256(file: File): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// 보관함 경로의 첫 폴더는 본인 id여야 한다(0006 정책). 파일 이름은 원래 이름을 documents.file_name에 남기고 경로에는 순번만 쓴다.
export async function uploadDocument(input: { caseId: string; file: File; side: "requirement" | "test"; index: number }, me: Me) {
  const client = db();
  const extension = input.file.name.includes(".") ? input.file.name.slice(input.file.name.lastIndexOf(".")) : "";
  const path = `${me.id}/${input.caseId}/${input.index}${extension.toLowerCase()}`;
  const { error: uploadError } = await client.storage.from("documents").upload(path, input.file, { upsert: true });
  if (uploadError) fail(`"${input.file.name}" 올리기`, uploadError);
  const { error } = await client.from("documents").insert({
    case_id: input.caseId, side: input.side, file_name: input.file.name, storage_path: path, content_hash: await sha256(input.file),
  });
  if (error) fail(`"${input.file.name}" 문서 기록`, error);
}

// 엔진 API에 로그인 토큰을 붙여 부른다. 토큰은 브라우저 세션에서 읽고 저장하지 않는다.
export async function engine(path: string, init: RequestInit = {}): Promise<Response> {
  const token = await currentAccessToken();
  if (!token.ok) throw new Error(token.message);
  return fetch(path, { ...init, headers: { ...(init.headers ?? {}), Authorization: `Bearer ${token.token}` } });
}

// 분석은 끝날 때까지 기다리는 요청이다(서울 서버 기준 판정까지 약 16초, 설명까지 약 22초). 그동안 화면은 analysis_runs를 읽어 단계를 보인다.
export function startAnalysis(caseId: string) {
  return runEngine(caseId, "analyze");
}

// 다시 분석(ERD 0009): 문서는 다시 읽지 않고 지금 요구사항·시험 항목으로 짝·판정·설명만(약 15~25초).
export function startReanalysis(caseId: string) {
  return runEngine(caseId, "reanalyze");
}

async function runEngine(caseId: string, action: "analyze" | "reanalyze"): Promise<{ ok: true } | { ok: false; message: string }> {
  try {
    const response = await engine(`/api/py/cases/${encodeURIComponent(caseId)}/${action}`, { method: "POST" });
    if (response.ok) return { ok: true };
    return { ok: false, message: errorText(response.status, await response.json().catch(() => null)) };
  } catch (error) {
    return { ok: false, message: error instanceof Error ? error.message : errorText(0, null) };
  }
}

export async function downloadOutputs(caseId: string, title: string): Promise<void> {
  const response = await engine(`/api/py/cases/${encodeURIComponent(caseId)}/outputs.xlsx`);
  if (!response.ok) throw new Error(errorText(response.status, await response.json().catch(() => null)));
  const url = URL.createObjectURL(await response.blob());
  const link = Object.assign(document.createElement("a"), { href: url, download: `${title.replace(/[\\/:*?"<>|]/g, "_")}-결과물.xlsx` });
  link.click();
  URL.revokeObjectURL(url);
}
