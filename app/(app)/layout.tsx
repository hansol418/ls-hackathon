import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";

// 로그인한 사람이 보는 화면의 공통 틀(왼쪽 메뉴, 챗봇 자리). 로그인·초대 화면은 (auth) 묶음이라 이 틀이 없다.
export default function AppLayout({ children }: { children: ReactNode }) {
  return <AppShell>{children}</AppShell>;
}
