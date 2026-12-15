import type {
  AdviceResponse,
  Application,
  ApplicationInput,
  MatchResult,
  Stats,
  Status,
} from "./types";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

interface ValidationIssue {
  loc: (string | number)[];
  msg: string;
}

function describe(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors: [{loc: ["body", "company"], msg: "..."}]
    return (detail as ValidationIssue[])
      .map((issue) => `${issue.loc.slice(1).join(".")} : ${issue.msg}`)
      .join(" ; ");
  }
  return fallback;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    let message = response.statusText || `HTTP ${response.status}`;
    try {
      message = describe((await response.json()).detail, message);
    } catch {
      // Not JSON: keep the status text.
    }
    throw new ApiError(response.status, message);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  body: JSON.stringify(body),
});

export const api = {
  list: () => request<Application[]>("/applications"),
  create: (data: ApplicationInput) => request<Application>("/applications", json("POST", data)),
  update: (id: number, patch: Partial<ApplicationInput>) =>
    request<Application>(`/applications/${id}`, json("PATCH", patch)),
  move: (id: number, status: Status) => api.update(id, { status }),
  remove: (id: number) => request<void>(`/applications/${id}`, { method: "DELETE" }),
  stats: () => request<Stats>("/stats"),
  match: (cv_text: string, offer_text: string) =>
    request<MatchResult>("/match", json("POST", { cv_text, offer_text })),
  advice: (cv_text: string, offer_text: string) =>
    request<AdviceResponse>("/advice", json("POST", { cv_text, offer_text })),
};
