"use client";

import { useAuth, useClerk, SignInButton, SignUpButton, UserButton } from "@clerk/nextjs";
import { usePathname } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { apiClient, setTokenProvider } from "@/lib/api-client";

interface DemoSession {
  signed_in: boolean;
  uploads_remaining: number | null;
  questions_remaining: number | null;
}

const SessionContext = createContext<DemoSession | null>(null);

export function DemoSessionProvider({ children }: { children: React.ReactNode }) {
  const { isLoaded, userId, getToken } = useAuth();
  const { openSignIn } = useClerk();
  const pathname = usePathname();
  const identity = isLoaded ? userId || "guest" : null;
  const identityRef = useRef(identity);
  identityRef.current = identity;
  const previousIdentity = useRef<string | null>(null);
  const initializedIdentity = useRef<string | null>(null);
  const [workspace, setWorkspace] = useState<{ owner: string; session: DemoSession } | null>(null);
  const [error, setError] = useState("");

  const loadSession = useCallback(async (initialize = false, signal?: AbortSignal) => {
    const owner = identityRef.current;
    if (!owner) return;
    try {
      const needsInitialization = initialize || initializedIdentity.current !== owner;
      const session = await apiClient<DemoSession>("/api/session", { method: needsInitialization ? "POST" : "GET", signal });
      if (identityRef.current !== owner || signal?.aborted) return;
      initializedIdentity.current = owner;
      setWorkspace({ owner, session });
      setError("");
    } catch (failure) {
      if (identityRef.current !== owner || signal?.aborted) return;
      setError(failure instanceof Error ? failure.message : "Your workspace is temporarily unavailable.");
    }
  }, []);

  useEffect(() => {
    if (!identity) return;
    initializedIdentity.current = null;
    setError("");
    const controller = new AbortController();
    const previous = previousIdentity.current;
    previousIdentity.current = identity;
    if (previous && previous !== "guest" && previous !== identity) {
      // Do not carry another account's conversation URL across account changes.
      const url = new URL(window.location.href);
      url.searchParams.delete("c");
      window.history.replaceState(null, "", url.pathname + url.search);
    }
    setTokenProvider(async () => {
      const token = await getToken();
      if (identity !== "guest" && !token) throw new Error("Please sign in again.");
      return token;
    });
    void loadSession(true, controller.signal);
    return () => { controller.abort(); setTokenProvider(null); };
  }, [identity, getToken, loadSession]);

  useEffect(() => {
    const prompt = () => { void openSignIn(); };
    const update = () => { void loadSession(); };
    window.addEventListener("rag:login-required", prompt);
    window.addEventListener("rag:usage-changed", update);
    return () => {
      window.removeEventListener("rag:login-required", prompt);
      window.removeEventListener("rag:usage-changed", update);
    };
  }, [openSignIn, loadSession]);

  // Auth screens must remain available even while the database is unavailable.
  if (pathname.startsWith("/sign-in") || pathname.startsWith("/sign-up")) return <>{children}</>;

  // Never render the previous account's document/chat state during an auth change.
  if (!identity || !workspace || workspace.owner !== identity) {
    return <div className="min-h-dvh bg-canvas text-ink flex flex-col items-center justify-center gap-4 p-8 text-center">
      <h1 className="text-xl font-semibold">RAG Knowledge Assistant</h1>
      <p role="status">{error || "Preparing your private workspace…"}</p>
      {error && <button className="rounded-lg bg-accent px-4 py-2 text-white" onClick={() => void loadSession(true)}>Try again</button>}
      {error && <SignInButton mode="modal"><button className="underline">Sign in</button></SignInButton>}
    </div>;
  }
  return <SessionContext.Provider value={workspace.session}>
    <div key={identity}>{children}</div>
  </SessionContext.Provider>;
}

export function DemoAccountBar() {
  const session = useContext(SessionContext);
  if (!session) return null;
  return <header className="shrink-0 border-b border-line bg-surface px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs text-muted">
    {session.signed_in ? <>
      <span>Private workspace · Only you can access your documents and chats</span>
      <UserButton />
    </> : <>
      <div>
        <p className="font-medium text-ink">Try it without signing in</p>
        <p>{session.uploads_remaining} PDF upload · {session.questions_remaining} question remaining. Sign in to continue after your trial.</p>
      </div>
      <div className="flex gap-2">
        <SignInButton mode="modal"><button className="rounded-lg border border-line px-3 py-2 text-ink">Sign in</button></SignInButton>
        <SignUpButton mode="modal"><button className="rounded-lg bg-accent px-3 py-2 text-white">Create account</button></SignUpButton>
      </div>
    </>}
  </header>;
}
