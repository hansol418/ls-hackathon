"use client";

import { createContext, useContext } from "react";
import type { Role } from "@/lib/types";

// 보기 역할(연구원 / 관리자)을 화면 어디서나 읽을 수 있게 한다. 로그인이 붙기 전까지의 임시 장치다.
const RoleContext = createContext<Role>("researcher");

export const RoleProvider = RoleContext.Provider;

export function useRole(): Role {
  return useContext(RoleContext);
}
