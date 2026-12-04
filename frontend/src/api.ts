export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { Accept: "application/json", ...(init?.body ? { "Content-Type": "application/json" } : {}) },
    ...init,
  });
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
  const response = await fetch(path, { headers: { Accept: "text/plain" } });
  if (!response.ok) throw new ApiError(response.status, response.statusText);
  return response.text();
}

export const api = {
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
