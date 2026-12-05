import { keyStore } from "./keyStore";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  const key = keyStore.get();
  if (key) headers.Authorization = `Bearer ${key}`;
  if (init?.body) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { headers, ...init });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      /* keep statusText */
    }
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

async function requestText(path: string): Promise<string> {
  const headers: Record<string, string> = { Accept: "text/plain" };
  const key = keyStore.get();
  if (key) headers.Authorization = `Bearer ${key}`;
  const response = await fetch(path, { headers });
  if (!response.ok) throw new ApiError(response.status, response.statusText);
  return response.text();
}

export const api = {
  health: () => request<{ status: string }>("/api/health"),
  register: (email: string, name: string) =>
    request<{ account: import("./types").Account; api_key: string }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, name }),
    }),
  me: () => request<import("./types").Me>("/api/auth/me"),
  rotateKey: () => request<{ api_key: string }>("/api/auth/rotate", { method: "POST" }),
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
};
