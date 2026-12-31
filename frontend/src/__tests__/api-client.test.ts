import { afterEach, describe, expect, it, vi } from "vitest";
import { apiClient, setTokenProvider } from "@/lib/api-client";

afterEach(() => { setTokenProvider(null); vi.unstubAllGlobals(); });

describe("demo API identity", () => {
  it("uses a fresh Clerk token and includes the guest cookie for handoff", async () => {
    const token = vi.fn().mockResolvedValue("clerk-session");
    const fetcher = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({ items: [] }) });
    vi.stubGlobal("fetch", fetcher);
    setTokenProvider(token);
    await apiClient("/api/documents");
    expect(token).toHaveBeenCalledOnce();
    const [url, options] = fetcher.mock.calls[0];
    expect(url).toBe("/api/documents");
    expect(options.credentials).toBe("include");
    expect(options.headers.Authorization).toBe("Bearer clerk-session");
    expect(options.headers).not.toHaveProperty("X-User-Id");
  });

  it("allows guests to call the API without an authorization header", async () => {
    const fetcher = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({}) });
    vi.stubGlobal("fetch", fetcher);
    setTokenProvider(async () => null);
    await apiClient("/api/session");
    expect(fetcher.mock.calls[0][1].headers).not.toHaveProperty("Authorization");
  });

  it("prompts Clerk sign-in when the backend rejects an exhausted demo", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 401, json: async () => ({ detail: { code: "LOGIN_REQUIRED", message: "Sign in to continue." } }) }));
    const prompt = vi.fn();
    window.addEventListener("rag:login-required", prompt);
    try {
      await expect(apiClient("/api/chat", { method: "POST" })).rejects.toThrow("Sign in to continue.");
      expect(prompt).toHaveBeenCalledOnce();
    } finally { window.removeEventListener("rag:login-required", prompt); }
  });

  it("refreshes demo usage after a successful upload", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 201, json: async () => ({}) }));
    const refresh = vi.fn();
    window.addEventListener("rag:usage-changed", refresh);
    try {
      await apiClient("/api/documents/upload", { method: "POST", body: new FormData() });
      expect(refresh).toHaveBeenCalledOnce();
    } finally { window.removeEventListener("rag:usage-changed", refresh); }
  });

  it("does not recursively refresh usage when initializing the session", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({}) }));
    const refresh = vi.fn();
    window.addEventListener("rag:usage-changed", refresh);
    try {
      await apiClient("/api/session", { method: "POST" });
      expect(refresh).not.toHaveBeenCalled();
    } finally { window.removeEventListener("rag:usage-changed", refresh); }
  });
});
