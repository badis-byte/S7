// Thin typed fetch wrapper around the BRAINVERSE backend.

import type {
  AnswerResult,
  CampaignSettings,
  Category,
  ConfirmedDigit,
  Dashboard,
  DigitPayload,
  Leaderboard,
  Player,
  PlayerStats,
  PublicStats,
  QuestionAdmin,
  QuestionSet,
  RecognizeResponse,
  Sample,
  SampleAuditEntry,
  SampleFilters,
  SampleList,
  SampleStatus,
  Session,
  SessionResults,
} from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, null, "Network error — could not reach the server.");
  }

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const detail = (data && (data.detail ?? data)) ?? "Request failed";
    const message = typeof detail === "string" ? detail : detail?.error ?? "Request failed";
    throw new ApiError(response.status, detail, message);
  }
  return data as T;
}

export const api = {
  // Anonymous player identity — lets someone keep playing under the same profile.
  createPlayer: (body: { nickname?: string | null }) =>
    request<Player>("/api/v1/players", { method: "POST", body: JSON.stringify(body) }),

  playerStats: (id: string) => request<PlayerStats>(`/api/v1/players/${id}`),

  updatePlayer: (id: string, body: { nickname?: string | null }) =>
    request<Player>(`/api/v1/players/${id}`, { method: "PATCH", body: JSON.stringify(body) }),

  createSession: (body: {
    nickname?: string | null;
    device_type?: string | null;
    consent_status: boolean;
    player_id?: string | null;
  }) => request<Session>("/api/v1/sessions", { method: "POST", body: JSON.stringify(body) }),

  getSession: (id: string) => request<Session>(`/api/v1/sessions/${id}`),

  completeSession: (id: string, body: { completion_time?: number | null; leaderboard_eligible: boolean }) =>
    request<Session>(`/api/v1/sessions/${id}/complete`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  categories: () => request<Category[]>("/api/v1/questions/categories"),

  randomQuestions: (params: { category?: string | null; mode?: string; limit?: number }) => {
    const search = new URLSearchParams();
    if (params.category) search.set("category", params.category);
    if (params.mode) search.set("mode", params.mode);
    if (params.limit) search.set("limit", String(params.limit));
    return request<QuestionSet>(`/api/v1/questions/random?${search.toString()}`);
  },

  recognize: (body: {
    session_id: string;
    question_id: string;
    device_type?: string | null;
    digits: DigitPayload[];
  }) =>
    request<RecognizeResponse>("/api/v1/recognize", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  submitAnswer: (body: {
    session_id: string;
    question_id: string;
    digits: ConfirmedDigit[];
    time_taken?: number | null;
    hint_used: boolean;
  }) =>
    request<AnswerResult>("/api/v1/answers", { method: "POST", body: JSON.stringify(body) }),

  publicStats: () => request<PublicStats>("/api/v1/stats/public"),

  leaderboard: (limit = 50) => request<Leaderboard>(`/api/v1/leaderboard?limit=${limit}`),

  sessionResults: (id: string) =>
    request<SessionResults>(`/api/v1/sessions/${id}/results`),
};

// --------------------------------------------------------------------------- admin

/**
 * Admin requests authenticate with a shared secret (`X-Admin-Token`) instead of a
 * session cookie. The token is held only in memory / sessionStorage, never sent to
 * any public endpoint.
 */
async function adminRequest<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Token": token,
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(0, null, "Network error — could not reach the server.");
  }

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const detail = (data && (data.detail ?? data)) ?? "Request failed";
    const message = typeof detail === "string" ? detail : detail?.error ?? "Request failed";
    throw new ApiError(response.status, detail, message);
  }
  return data as T;
}

async function adminDownload(path: string, token: string, filename: string): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { headers: { "X-Admin-Token": token } });
  } catch {
    throw new ApiError(0, null, "Network error — could not reach the server.");
  }
  if (!response.ok) {
    const text = await response.text();
    let detail: unknown = "Export failed";
    try {
      detail = text ? (JSON.parse(text).detail ?? text) : detail;
    } catch {
      detail = text || detail;
    }
    throw new ApiError(response.status, detail, "Export failed");
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export const adminApi = {
  dashboard: (token: string) => adminRequest<Dashboard>("/api/v1/admin/dashboard", token),

  samples: (token: string, filters: SampleFilters = {}) => {
    const search = new URLSearchParams();
    if (filters.digit != null) search.set("digit", String(filters.digit));
    if (filters.status) search.set("sample_status", filters.status);
    if (filters.question_id) search.set("question_id", filters.question_id);
    if (filters.category) search.set("category", filters.category);
    search.set("limit", String(filters.limit ?? 50));
    search.set("offset", String(filters.offset ?? 0));
    return adminRequest<SampleList>(`/api/v1/admin/samples?${search.toString()}`, token);
  },

  updateSample: (
    token: string,
    id: string,
    body: { sample_status?: SampleStatus; confirmed_label?: number; note?: string },
  ) =>
    adminRequest<Sample>(`/api/v1/admin/samples/${id}`, token, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  sampleAudit: (token: string, id: string) =>
    adminRequest<SampleAuditEntry[]>(`/api/v1/admin/samples/${id}/audit`, token),

  questions: (token: string) => adminRequest<QuestionAdmin[]>("/api/v1/admin/questions", token),

  updateQuestion: (token: string, id: string, body: Record<string, unknown>) =>
    adminRequest<QuestionAdmin>(`/api/v1/admin/questions/${id}`, token, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  campaign: (token: string) => adminRequest<CampaignSettings>("/api/v1/admin/campaign", token),

  updateCampaign: (
    token: string,
    body: { participation_open?: boolean; leaderboard_enabled?: boolean; sample_target?: number | null },
  ) =>
    adminRequest<CampaignSettings>("/api/v1/admin/campaign", token, {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  exportDataset: (
    token: string,
    scope: "all" | "accepted" | "confirmed",
    filters: SampleFilters = {},
  ) => {
    const search = new URLSearchParams({ scope });
    if (filters.digit != null) search.set("digit", String(filters.digit));
    if (filters.question_id) search.set("question_id", filters.question_id);
    if (filters.category) search.set("category", filters.category);
    return adminDownload(
      `/api/v1/admin/export?${search.toString()}`,
      token,
      `brainverse-dataset-${scope}.zip`,
    );
  },
};

export function detectDeviceType(): string {
  if (typeof navigator === "undefined") return "unknown";
  const ua = navigator.userAgent.toLowerCase();
  if (/ipad|tablet/.test(ua)) return "tablet";
  if (/mobi|android|iphone/.test(ua)) return "mobile";
  return "desktop";
}
