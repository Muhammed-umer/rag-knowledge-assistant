"use client";

import React, { Suspense } from "react";
import { Sidebar } from "./Sidebar";
import { DemoAccountBar } from "@/components/auth/DemoSessionProvider";

interface AppLayoutProps {
  children: React.ReactNode;
  activeConversationId?: string | null;
  onNewChat?: () => void;
  refreshTrigger?: number;
}

export function AppLayout({
  children,
  activeConversationId,
  onNewChat,
  refreshTrigger,
}: AppLayoutProps) {
  return (
    <div className="flex flex-col lg:flex-row h-dvh bg-canvas text-ink overflow-hidden font-sans">
      <Suspense fallback={<div className="w-72 bg-surface border-r border-line hidden lg:block" />}>
        <Sidebar
          activeConversationId={activeConversationId}
          onNewChat={onNewChat}
          refreshTrigger={refreshTrigger}
        />
      </Suspense>
      <main className="flex-1 flex flex-col min-w-0 min-h-0 overflow-hidden relative">
        <DemoAccountBar />
        {children}
      </main>
    </div>
  );
}
