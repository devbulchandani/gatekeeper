import { keyStore } from "./keyStore";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function authHeaders(): Record<string, string> {
  // Explicit API keys win over the session cookie on the server; the cookie is sent automatically.
  const key = keyStore.get();
  return key ? { Authorization: `Bearer ${key}` } : {};
}

function handleUnauthorized(path: string, status: number) {
  if (status !== 401) return;
  if (path.startsWith("/api/auth/")) return;
  window.dispatchEvent(new CustomEvent("gk:unauthorized"));
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json", ...authHeaders() };
  if (init?.body) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { ...init, headers, credentials: "same-origin" });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      /* keep statusText */
    }
    handleUnauthorized(path, response.status);
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

async function requestText(path: string): Promise<string> {
  const response = await fetch(path, {
    headers: { Accept: "text/plain", ...authHeaders() },
    credentials: "same-origin",
  });
  if (!response.ok) {
    handleUnauthorized(path, response.status);
    throw new ApiError(response.status, response.statusText);
  }
  return response.text();
}

export const api = {
  health: () => request<{ status: string }>("/api/health"),
  signup: (email: string, password: string, name: string) =>
    request<{ account: import("./types").Account }>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password, name }),
    }),
  login: (email: string, password: string) =>
    request<{ account: import("./types").Account }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),
  me: () => request<import("./types").Me>("/api/auth/me"),
  changePassword: (newPassword: string, currentPassword?: string) =>
    request<{ ok: boolean }>("/api/auth/password", {
      method: "POST",
      body: JSON.stringify({ new_password: newPassword, current_password: currentPassword ?? null }),
    }),
  listKeys: () => request<import("./types").ApiKeyRecord[]>("/api/auth/keys"),
  createKey: (label: string) =>
    request<{ api_key: string; record: import("./types").ApiKeyRecord }>("/api/auth/keys", {
      method: "POST",
      body: JSON.stringify({ label }),
    }),
  revokeKey: (id: string) =>
    request<{ ok: boolean }>(`/api/auth/keys/${encodeURIComponent(id)}`, { method: "DELETE" }),
  overview: () => request<import("./types").Overview>("/api/overview"),
  task: (id: string) => request<import("./types").TaskDetail>(`/api/tasks/${encodeURIComponent(id)}`),
  audit: (id: string) => request<import("./types").Audit>(`/api/tasks/${encodeURIComponent(id)}/audit`),
  tests: (id: string) => requestText(`/api/tasks/${encodeURIComponent(id)}/tests`),
  patch: (id: string) => requestText(`/api/tasks/${encodeURIComponent(id)}/patch`),
  logs: (id: string) => request<import("./types").LogEntry[]>(`/api/tasks/${encodeURIComponent(id)}/logs`),
  log: (id: string, name: string) =>
    requestText(`/api/tasks/${encodeURIComponent(id)}/logs/${name.split("/").map(encodeURIComponent).join("/")}`),
  campaigns: () => request<import("./types").CampaignReport[]>("/api/campaigns"),
  aggregate: (protocol = "single_shot") =>
    request<import("./types").AggregateCurve>(`/api/evaluations/aggregate?protocol=${encodeURIComponent(protocol)}`),
  evaluation: (id: string, protocol = "single_shot") =>
    request<import("./types").EvaluationDetail>(
      `/api/evaluations/${encodeURIComponent(id)}?protocol=${encodeURIComponent(protocol)}`,
    ),
  // Long-running work is submitted as a job (202) and polled; `sync` is the blocking variant.
  generateTask: (repo: string, seed: number | null) =>
    request<import("./types").JobSubmitted>("/api/tasks/generate", {
      method: "POST",
      body: JSON.stringify({ repo, seed, mode: "llm" }),
    }),
  auditTask: (id: string) =>
    request<import("./types").JobSubmitted>(`/api/tasks/${encodeURIComponent(id)}/audit`, {
      method: "POST",
    }),
  evaluateTask: (id: string, models: string[], tiers: string[], protocol: string) =>
    request<import("./types").JobSubmitted>(`/api/tasks/${encodeURIComponent(id)}/evaluate`, {
      method: "POST",
      body: JSON.stringify({ models, tiers, protocol }),
    }),
  job: (id: string) => request<import("./types").JobSnapshot>(`/api/jobs/${encodeURIComponent(id)}`),
  jobs: () => request<import("./types").JobSnapshot[]>("/api/jobs"),
};
