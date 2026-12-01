import axios, { AxiosError } from "axios";

const TOKEN_KEY = "pm_access_token";
export const UNAUTHORIZED_EVENT = "pm:unauthorized";

// NOTE (documented trade-off): the token lives in localStorage for this assignment build.
// For production prefer an HttpOnly/Secure/SameSite cookie or a BFF (see docs/architecture.md section 7).
export const tokenStore = {
  get: (): string | null => (typeof window === "undefined" ? null : window.localStorage.getItem(TOKEN_KEY)),
  set: (token: string): void => window.localStorage.setItem(TOKEN_KEY, token),
  clear: (): void => window.localStorage.removeItem(TOKEN_KEY),
};

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1",
  headers: { "Content-Type": "application/json" },
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) config.headers.set("Authorization", `Bearer ${token}`);
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (error: AxiosError) => {
    const isAuthCall = error.config?.url?.startsWith("/auth/login") || error.config?.url?.startsWith("/auth/register");
    if (error.response?.status === 401 && !isAuthCall && tokenStore.get()) {
      tokenStore.clear();
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
    }
    return Promise.reject(error);
  },
);

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public fieldErrors: Record<string, string> = {},
  ) {
    super(message);
  }
}

interface ValidationItem {
  loc?: (string | number)[];
  msg?: string;
}

/** Normalise any thrown value into an ApiError with a user-safe message (see docs/design.md section 6). */
export function normalizeError(err: unknown): ApiError {
  if (err instanceof ApiError) return err;
  if (axios.isAxiosError(err)) {
    const status = err.response?.status ?? 0;
    const detail: unknown = (err.response?.data as { detail?: unknown } | undefined)?.detail;
    if (status === 0) return new ApiError(0, "Cannot reach the server. Check your connection and try again.");
    if (status === 422 && Array.isArray(detail)) {
      const fieldErrors: Record<string, string> = {};
      for (const item of detail as ValidationItem[]) {
        const field = item.loc?.[item.loc.length - 1];
        if (typeof field === "string" && item.msg && !(field in fieldErrors)) {
          fieldErrors[field] = item.msg.replace(/^Value error, /, "");
        }
      }
      return new ApiError(422, "Please correct the highlighted fields.", fieldErrors);
    }
    const text = typeof detail === "string" ? detail : undefined;
    switch (status) {
      case 401:
        return new ApiError(401, text ?? "Please sign in to continue.");
      case 403:
        return new ApiError(403, text ?? "You do not have permission to do that.");
      case 404:
        return new ApiError(404, "This item is unavailable.");
      case 409:
        return new ApiError(409, text ?? "This conflicts with existing data.");
      case 422:
        return new ApiError(422, text ?? "The request could not be processed.");
      default:
        return new ApiError(status, status >= 500 ? "Something went wrong on our side. Please try again." : (text ?? "Request failed."));
    }
  }
  return new ApiError(0, "Unexpected error. Please try again.");
}
