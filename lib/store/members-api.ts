"use client";

// 구성원 관리(ADM-01) 엔진 API 부르기. 계정 만들기·로그인 막기는 secret 키가 필요해 서버가 한다.
import { errorText } from "../chatbot/chat-rules";
import type { Member } from "../mock-admin";
import type { Role } from "../types";
import { engine } from "./supabase-analysis";

type ApiMember = { id: string; email: string; display_name: string; role: Role; is_active: boolean };

async function call(path: string, init?: RequestInit): Promise<unknown> {
  const response = await engine(`/api/py/admin/members${path}`, { ...init, headers: { "Content-Type": "application/json" } });
  const body = await response.json().catch(() => null);
  if (response.status === 404 && !(body as { error?: unknown } | null)?.error) {
    throw new Error("구성원 관리 기능을 서버에서 찾지 못했어요(서버가 옛 버전일 수 있어요). 잠시 뒤 새로고침해 주세요.");
  }
  if (!response.ok) throw new Error(errorText(response.status, body));
  return body;
}

export async function listMembers(): Promise<Member[]> {
  const body = (await call("")) as { members: ApiMember[] };
  return body.members.map((m) => ({ id: m.id, name: m.display_name || m.email, email: m.email, role: m.role,
    status: m.is_active ? "active" : "inactive" }));
}

export async function createMember(input: { email: string; displayName: string; role: Role; password: string }): Promise<void> {
  await call("", { method: "POST", body: JSON.stringify({ email: input.email, display_name: input.displayName, role: input.role, password: input.password }) });
}

export async function updateMember(id: string, change: { role?: Role; isActive?: boolean }): Promise<void> {
  await call(`/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify({ role: change.role, is_active: change.isActive }) });
}
