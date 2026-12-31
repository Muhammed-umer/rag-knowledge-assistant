"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  Brain,
  MessageSquare,
  Files,
  Plus,
  Trash2,
  Menu,
  X,
  Loader2,
} from "lucide-react";
import { listConversations, deleteConversation } from "@/lib/conversation-api";
import { ConversationItem } from "@/types/conversation";
import { ConfirmationDialog } from "@/components/ui/ConfirmationDialog";

interface SidebarProps {
  onNewChat?: () => void;
  activeConversationId?: string | null;
  refreshTrigger?: number;
}

export function Sidebar({
  onNewChat,
  activeConversationId,
  refreshTrigger = 0,
}: SidebarProps) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const currentConvId = activeConversationId || searchParams.get("c");

  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<ConversationItem | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [isOpenMobile, setIsOpenMobile] = useState(false);

  const fetchConversations = async () => {
    try {
      setLoading(true);
      const res = await listConversations();
      setConversations(res.items || []);
    } catch {
      // Backend may be offline or unconfigured
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConversations();
  }, [refreshTrigger]);

  const handleDeleteClick = (e: React.MouseEvent, conversation: ConversationItem) => {
    e.preventDefault();
    e.stopPropagation();
    setDeleteError(null);
    setPendingDelete(conversation);
  };

  const handleDelete = async () => {
    if (!pendingDelete || deletingId) return;
    const id = pendingDelete.id;
    try {
      setDeleteError(null);
      setDeletingId(id);
      await deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      setPendingDelete(null);
      if (currentConvId === id) {
        if (onNewChat) {
          onNewChat();
        } else {
          router.push("/");
        }
      }
    } catch (err: any) {
      setDeleteError(err.message || "Couldn't delete this conversation. Please try again.");
    } finally {
      setDeletingId(null);
    }
  };

  const handleNewChatClick = () => {
    if (onNewChat) {
      onNewChat();
    } else {
      router.push("/");
    }
    setIsOpenMobile(false);
  };

  return (
    <>
      {/* Mobile Top Bar */}
      <div className="lg:hidden flex items-center justify-between p-4 bg-surface border-b border-line text-ink">
        <Link href="/" className="flex items-center gap-2 font-bold text-lg">
          <Brain className="w-6 h-6 text-accent" />
          <span>RAG Assistant</span>
        </Link>
        <button
          onClick={() => setIsOpenMobile(!isOpenMobile)}
          className="p-2 rounded-lg bg-hover text-ink hover:text-ink"
          aria-label="Toggle Navigation"
          aria-controls="workspace-navigation"
          aria-expanded={isOpenMobile}
        >
          {isOpenMobile ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Backdrop for Mobile */}
      {isOpenMobile && (
        <div
          className="lg:hidden fixed inset-0 z-40 bg-black/40"
          onClick={() => setIsOpenMobile(false)}
        />
      )}

      {/* Sidebar Container */}
      <aside
        id="workspace-navigation"
        className={`fixed lg:static top-0 bottom-0 left-0 z-50 w-72 max-w-[85vw] bg-surface border-r border-line flex flex-col transition-transform duration-200 ease-in-out ${
          isOpenMobile ? "visible translate-x-0" : "invisible -translate-x-full lg:visible lg:translate-x-0"
        }`}
      >
        {/* Brand */}
        <div className="p-5 border-b border-line flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3 group">
            <div className="p-2 rounded-xl bg-accent/10 border border-accent/20 text-accent group-hover:bg-accent/20 transition">
              <Brain className="w-6 h-6" />
            </div>
            <div>
              <span className="font-bold text-base text-ink block">RAG Assistant</span>
            </div>
          </Link>
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setIsOpenMobile(false)}
            className="lg:hidden p-3 rounded-lg hover:bg-hover"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Action: New Chat */}
        <div className="p-4">
          <button
            onClick={handleNewChatClick}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-accent hover:bg-accent-strong text-white font-medium text-sm transition shadow-sm shadow-accent/30"
          >
            <Plus className="w-4 h-4" />
            <span>New Conversation</span>
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="px-4 space-y-1">
          <Link
            href="/"
            onClick={() => setIsOpenMobile(false)}
            className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
              pathname === "/"
                ? "bg-hover text-accent font-semibold"
                : "text-ink hover:bg-hover/60 hover:text-ink"
            }`}
          >
            <MessageSquare className="w-4 h-4" />
            <span>Chat</span>
          </Link>

          <Link
            href="/documents"
            onClick={() => setIsOpenMobile(false)}
            className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
              pathname === "/documents"
                ? "bg-hover text-accent font-semibold"
                : "text-ink hover:bg-hover/60 hover:text-ink"
            }`}
          >
            <Files className="w-4 h-4" />
            <span>Documents</span>
          </Link>
        </nav>

        {/* Recent Conversations */}
        <div className="flex-1 overflow-y-auto px-4 mt-6">
          <div className="flex items-center justify-between pb-2 mb-2 border-b border-line/60">
            <span className="text-xs font-semibold text-muted uppercase tracking-wider">
              Recent Chats
            </span>
            {loading && <Loader2 className="w-3 h-3 text-muted animate-spin" />}
          </div>

          <div className="space-y-1">
            {conversations.length === 0 && !loading ? (
              <div className="py-6 text-center text-xs text-muted">
                No conversations yet
              </div>
            ) : (
              conversations.map((conv) => {
                const isActive = currentConvId === conv.id;
                return (
                  <div
                    key={conv.id}
                    className={`group flex items-center justify-between px-3 py-2 rounded-lg text-xs transition cursor-pointer ${
                      isActive
                        ? "bg-hover text-accent-strong font-medium"
                        : "text-muted hover:bg-hover/50 hover:text-ink"
                    }`}
                    onClick={() => {
                      router.push(`/?c=${conv.id}`);
                      setIsOpenMobile(false);
                    }}
                  >
                    <div className="flex items-center gap-2 truncate pr-2">
                      <MessageSquare className="w-3.5 h-3.5 shrink-0 text-muted group-hover:text-muted" />
                      <span className="truncate">{conv.title || "Untitled Conversation"}</span>
                    </div>

                    <button
                      onClick={(e) => handleDeleteClick(e, conv)}
                      disabled={deletingId === conv.id}
                      className="lg:opacity-0 group-hover:opacity-100 focus-visible:opacity-100 hover:text-danger text-muted p-3 rounded transition"
                      title="Delete conversation"
                    >
                      {deletingId === conv.id ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Trash2 className="w-3.5 h-3.5" />
                      )}
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Footer Identity */}
        <div className="p-4 border-t border-line text-xs text-muted flex items-center justify-between">
          <span className="flex items-center gap-1.5 truncate">
            <Brain className="w-3.5 h-3.5 text-accent shrink-0" aria-hidden="true" />
            <span className="truncate">Your workspace</span>
          </span>
          <span className="text-[10px] text-muted">v1.0.0</span>
        </div>
      </aside>
      <ConfirmationDialog
        open={pendingDelete !== null}
        title="Delete conversation?"
        description={`This will permanently delete “${pendingDelete?.title || "Untitled conversation"}” and its messages. Your uploaded documents will stay in your workspace.`}
        confirmLabel="Delete conversation"
        busy={deletingId !== null}
        error={deleteError}
        onConfirm={handleDelete}
        onClose={() => { setPendingDelete(null); setDeleteError(null); }}
      />
    </>
  );
}
