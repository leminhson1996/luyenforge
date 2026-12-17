"use client";

import { useCallback, useEffect, useState } from "react";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new Error("Can't reach LuyenForge. Is the app still running?");
  }
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      detail =
        res.status >= 500
          ? "Can't reach the LuyenForge backend. Start it with ./dev.sh and reload."
          : `Request failed (${res.status})`;
    }
    throw new Error(detail);
  }
  return res.json();
}

export function post<T>(path: string, body?: unknown, method = "POST") {
  return api<T>(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
}

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!path) return;
    let alive = true;
    api<T>(path)
      .then((d) => {
        if (alive) {
          setData(d);
          setError(null);
        }
      })
      .catch((e: Error) => {
        if (alive) setError(e.message);
      });
    return () => {
      alive = false;
    };
  }, [path, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data, error, reload };
}

// ---------- shared types ----------

export type Status =
  | "tested_out"
  | "mastered"
  | "practiced"
  | "in_progress"
  | "available"
  | "locked"
  | "planned";

export interface SkillState {
  status: Status;
  mastery: number;
  exercise_score: number;
  cards_total: number;
  cards_retained: number;
}

export interface Track {
  id: string;
  name: string;
  color: string;
}

export const STATUS_LABEL: Record<Status, string> = {
  tested_out: "Tested out",
  mastered: "Mastered",
  practiced: "Practiced",
  in_progress: "In progress",
  available: "Ready",
  locked: "Locked",
  planned: "Coming soon",
};

export const STATUS_STYLE: Record<Status, string> = {
  tested_out: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  mastered: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  practiced: "bg-teal-500/15 text-teal-300 border-teal-500/30",
  in_progress: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  available: "bg-zinc-100/10 text-zinc-100 border-zinc-100/25",
  locked: "bg-zinc-800/60 text-zinc-500 border-zinc-700",
  planned: "bg-zinc-800/60 text-zinc-500 border-zinc-700",
};


export interface ConfigInfo {
  ai: boolean;
  runner: string;
  labs: boolean;
  ws_base: string;
}

let _config: Promise<ConfigInfo> | null = null;
export function getConfig(): Promise<ConfigInfo> {
  if (!_config) _config = api<ConfigInfo>("/config").catch(() => ({ ai: false, runner: "local", labs: false, ws_base: "" }));
  return _config;
}

export const PRACTICE_LABEL: Record<string, string> = {
  exercise: "Coding exercise",
  lab: "Hands-on lab",
  model: "Model builder",
  scenario: "Role-play",
};
