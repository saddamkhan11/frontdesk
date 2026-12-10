"use client";
// Shares "who is logged in + which building + role" with every page inside the app,
// so each page doesn't have to fetch /me again.
import { createContext, useContext } from "react";
import type { Me } from "@/lib/types";

export const MemberContext = createContext<Me | null>(null);

export function useMe(): Me {
  const me = useContext(MemberContext);
  if (!me) throw new Error("useMe() must be used inside the (app) layout");
  return me;
}

export function useIsAdmin(): boolean {
  return useMe().membership?.role === "admin";
}
