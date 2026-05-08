"use client";

const TOKEN_KEY = "vocamv.token";

export const API_BASE =
  typeof window === "undefined"
    ? process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
    : "";  // browser uses Next.js rewrite (/api -> backend)

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem(TOKEN_KEY, token);
  else window.localStorage.removeItem(TOKEN_KEY);
}

interface ApiOptions extends RequestInit {
  json?: unknown;
  auth?: boolean;
  formData?: FormData;
}

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, detail: unknown, message: string) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

export async function api<T = unknown>(path: string, opts: ApiOptions = {}): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(opts.headers as Record<string, string> | undefined),
  };

  const init: RequestInit = { ...opts, headers };

  if (opts.auth !== false) {
    const t = getToken();
    if (t) headers.Authorization = `Bearer ${t}`;
  }

  if (opts.json !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(opts.json);
  } else if (opts.formData) {
    init.body = opts.formData;
  }

  const url = path.startsWith("http") ? path : `${API_BASE}${path}`;
  const res = await fetch(url, init);

  if (!res.ok) {
    let detail: unknown = null;
    try {
      detail = await res.json();
    } catch {
      detail = await res.text();
    }
    const msg =
      typeof detail === "object" && detail && "detail" in (detail as Record<string, unknown>)
        ? String((detail as Record<string, unknown>).detail)
        : `Request failed: ${res.status}`;
    throw new ApiError(res.status, detail, msg);
  }

  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return (await res.json()) as T;
  return (await res.text()) as unknown as T;
}

// ---------- typed endpoints ----------
export interface User {
  id: number;
  email: string;
  username: string;
  role: "user" | "premium" | "admin";
  is_active: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  owner_id: number;
  title: string;
  mood: string;
  lyrics: string;
  description: string;
  audio_path: string | null;
  audio_duration_sec: number | null;
  status: "draft" | "ready" | "rendering" | "done" | "failed";
  created_at: string;
  updated_at: string;
}

export interface RenderJob {
  id: number;
  project_id: number;
  status: "queued" | "running" | "success" | "failed" | "canceled";
  progress: number;
  error: string | null;
  preset: string;
  width: number;
  height: number;
  fps: number;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  download_url: string | null;
}

export interface Analysis {
  id: number;
  project_id: number;
  bpm: number | null;
  key: string | null;
  energy: number | null;
  valence: number | null;
  danceability: number | null;
  suggested_mood: string | null;
  extras: { waveform?: number[]; duration?: number } | null;
  created_at: string;
}
