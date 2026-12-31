/**
 * Centralized API Client for RAG Knowledge Assistant
 */

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || ""
).replace(/\/$/, "");

let tokenProvider: (() => Promise<string | null>) | null = null;

export function setTokenProvider(provider: (() => Promise<string | null>) | null) {
  tokenProvider = provider;
}

export class ApiError extends Error {
  status: number;
  data: any;

  constructor(status: number, message: string, data?: any) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

interface RequestOptions extends RequestInit {
  params?: Record<string, string | number | boolean | undefined>;
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { params, headers, body, ...customConfig } = options;

  let url = `${API_BASE_URL}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;

  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null) {
        searchParams.append(key, String(val));
      }
    });
    const queryString = searchParams.toString();
    if (queryString) {
      url += `?${queryString}`;
    }
  }

  const isFormData = typeof FormData !== "undefined" && body instanceof FormData;

  const requestHeaders: Record<string, string> = {
    ...(headers as Record<string, string>),
  };

  const token = tokenProvider ? await tokenProvider() : null;
  if (token) requestHeaders.Authorization = `Bearer ${token}`;

  if (!isFormData) {
    requestHeaders["Content-Type"] = "application/json";
    requestHeaders["Accept"] = "application/json";
  }

  const response = await fetch(url, {
    credentials: "include",
    cache: "no-store",
    ...customConfig,
    headers: requestHeaders,
    body,
  });

  if (!response.ok) {
    let errorMessage = `HTTP ${response.status} ${response.statusText}`;
    let errorData = null;

    try {
      errorData = await response.json();
      if (errorData?.detail) {
        if (typeof errorData.detail === "string") {
          errorMessage = errorData.detail;
        } else if (Array.isArray(errorData.detail)) {
          // Pydantic validation error list
          errorMessage = errorData.detail
            .map((err: any) => `${err.loc?.join(".") || "field"}: ${err.msg}`)
            .join("; ");
        } else if (errorData.detail.message) {
          errorMessage = errorData.detail.message;
          if (errorData.detail.code === "LOGIN_REQUIRED" && typeof window !== "undefined") {
            window.dispatchEvent(new Event("rag:login-required"));
          }
        }
      }
    } catch {
      // Non-JSON response
      try {
        const text = await response.text();
        if (text) errorMessage = text;
      } catch {
        // Fallback
      }
    }

    throw new ApiError(response.status, errorMessage, errorData);
  }

  // Handle empty 204 or void responses
  if (endpoint !== "/api/session" && options.method && options.method.toUpperCase() !== "GET" && typeof window !== "undefined") {
    window.dispatchEvent(new Event("rag:usage-changed"));
  }
  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}
