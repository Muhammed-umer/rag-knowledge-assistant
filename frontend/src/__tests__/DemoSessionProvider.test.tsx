import React from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  auth: { isLoaded: true, userId: null as string | null, getToken: vi.fn() },
  openSignIn: vi.fn(), api: vi.fn(), registerToken: vi.fn(), pathname: "/",
}));
vi.mock("@clerk/nextjs", () => ({
  useAuth: () => mocks.auth,
  useClerk: () => ({ openSignIn: mocks.openSignIn }),
  SignInButton: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  SignUpButton: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  UserButton: () => <span>Account menu</span>,
}));
vi.mock("next/navigation", () => ({ usePathname: () => mocks.pathname }));
vi.mock("@/lib/api-client", () => ({ apiClient: mocks.api, setTokenProvider: mocks.registerToken }));
import { DemoSessionProvider, DemoAccountBar } from "@/components/auth/DemoSessionProvider";

const guest = { signed_in: false, uploads_remaining: 1, questions_remaining: 1 };
const account = { signed_in: true, uploads_remaining: null, questions_remaining: null };

beforeEach(() => {
  vi.clearAllMocks();
  mocks.auth.isLoaded = true;
  mocks.auth.userId = null;
  mocks.auth.getToken.mockResolvedValue(null);
  mocks.pathname = "/";
});

describe("private workspace lifecycle", () => {
  it("initializes a guest before mounting the document and chat screens", async () => {
    let finish: (value: typeof guest) => void = () => {};
    mocks.api.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
    render(<DemoSessionProvider><DemoAccountBar /><p>Document screen</p></DemoSessionProvider>);
    expect(screen.queryByText("Document screen")).not.toBeInTheDocument();
    expect(mocks.api).toHaveBeenCalledWith("/api/session", expect.objectContaining({ method: "POST" }));
    await act(async () => { finish(guest); });
    expect(screen.getByText("Document screen")).toBeInTheDocument();
    expect(screen.getByText(/1 PDF upload · 1 question remaining/)).toBeInTheDocument();
  });

  it("refreshes remaining quota and opens Clerk on a quota rejection", async () => {
    mocks.api.mockResolvedValueOnce(guest).mockResolvedValue({ ...guest, uploads_remaining: 0 });
    render(<DemoSessionProvider><DemoAccountBar /></DemoSessionProvider>);
    await screen.findByText(/1 PDF upload · 1 question remaining/);
    act(() => { window.dispatchEvent(new Event("rag:usage-changed")); });
    await screen.findByText(/0 PDF upload · 1 question remaining/);
    expect(mocks.api).toHaveBeenLastCalledWith("/api/session", expect.objectContaining({ method: "GET" }));
    act(() => { window.dispatchEvent(new Event("rag:login-required")); });
    expect(mocks.openSignIn).toHaveBeenCalledOnce();
  });

  it("hides the previous account immediately while a new account is initializing", async () => {
    mocks.auth.userId = "user_alice";
    mocks.auth.getToken.mockResolvedValue("alice-token");
    mocks.api.mockResolvedValueOnce(account);
    const { rerender } = render(<DemoSessionProvider><p>Alice private PDF</p></DemoSessionProvider>);
    await screen.findByText("Alice private PDF");
    let finish: (value: typeof account) => void = () => {};
    mocks.api.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
    mocks.auth.userId = "user_bob";
    rerender(<DemoSessionProvider><p>Bob private PDF</p></DemoSessionProvider>);
    expect(screen.queryByText("Alice private PDF")).not.toBeInTheDocument();
    expect(screen.queryByText("Bob private PDF")).not.toBeInTheDocument();
    await act(async () => { finish(account); });
    expect(screen.getByText("Bob private PDF")).toBeInTheDocument();
  });

  it("waits for the authenticated guest claim before remounting the workspace", async () => {
    mocks.api.mockResolvedValueOnce(guest);
    const { rerender } = render(<DemoSessionProvider><p>Guest document</p></DemoSessionProvider>);
    await screen.findByText("Guest document");
    let claim: (value: typeof account) => void = () => {};
    mocks.api.mockImplementation(() => new Promise(resolve => { claim = resolve; }));
    mocks.auth.userId = "user_alice";
    mocks.auth.getToken.mockResolvedValue("alice-token");
    rerender(<DemoSessionProvider><p>Claimed document</p></DemoSessionProvider>);
    expect(screen.queryByText("Guest document")).not.toBeInTheDocument();
    expect(screen.queryByText("Claimed document")).not.toBeInTheDocument();
    await act(async () => { claim(account); });
    expect(screen.getByText("Claimed document")).toBeInTheDocument();
  });

  it("keeps sign-in screens available when the database is unavailable", async () => {
    mocks.pathname = "/sign-in";
    mocks.api.mockRejectedValue(new Error("Database unavailable"));
    render(<DemoSessionProvider><p>Clerk sign-in form</p></DemoSessionProvider>);
    await waitFor(() => expect(mocks.api).toHaveBeenCalled());
    expect(screen.getByText("Clerk sign-in form")).toBeInTheDocument();
  });

  it("retries the claim instead of skipping it when a guest request finishes during login", async () => {
    mocks.api.mockResolvedValueOnce(guest);
    const { rerender } = render(<DemoSessionProvider><p>Guest PDF</p></DemoSessionProvider>);
    await screen.findByText("Guest PDF");
    mocks.api.mockRejectedValueOnce(new Error("Your demo request is still finishing."));
    mocks.auth.userId = "user_alice";
    mocks.auth.getToken.mockResolvedValue("alice-token");
    rerender(<DemoSessionProvider><p>Claimed PDF</p></DemoSessionProvider>);
    await screen.findByText("Your demo request is still finishing.");
    mocks.api.mockResolvedValue(account);
    act(() => { window.dispatchEvent(new Event("rag:usage-changed")); });
    await screen.findByText("Claimed PDF");
    expect(mocks.api).toHaveBeenLastCalledWith("/api/session", expect.objectContaining({ method: "POST" }));
  });
});
