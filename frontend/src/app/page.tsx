"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AppLayout } from "@/components/layout/AppLayout";
import { ChatMessagesList } from "@/components/chat/ChatMessagesList";
import { ChatInputBar } from "@/components/chat/ChatInputBar";
import { sendChatMessage } from "@/lib/chat-api";
import { getConversation } from "@/lib/conversation-api";
import { listDocuments } from "@/lib/document-api";
import { ChatMessage } from "@/types/chat";
import { DocumentItem } from "@/types/document";

function ChatContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const urlConvId = searchParams.get("c");

  const [activeConvId, setActiveConvId] = useState<string | null>(urlConvId);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // 1. Fetch available documents for scope selection
  useEffect(() => {
    async function loadDocs() {
      try {
        const res = await listDocuments();
        setDocuments(res.items || []);
      } catch {
        // Backend may be unconfigured or offline
      }
    }
    loadDocs();
  }, []);

  // 2. Load conversation messages when URL or active conversation changes
  useEffect(() => {
    setActiveConvId(urlConvId);
    if (!urlConvId) {
      setMessages([]);
      return;
    }

    async function loadConvHistory(convId: string) {
      try {
        setError(null);
        setLoading(true);
        const res = await getConversation(convId);
        const mapped: ChatMessage[] = (res.messages || []).map((m) => ({
          id: m.id,
          role: m.role as "user" | "assistant",
          content: m.content,
          citations: m.citations || [],
          created_at: m.created_at,
        }));
        setMessages(mapped);
      } catch (err: any) {
        setError(err.message || "Failed to load conversation history.");
        setMessages([]);
      } finally {
        setLoading(false);
      }
    }

    loadConvHistory(urlConvId);
  }, [urlConvId]);

  // 3. Handle sending a new message
  const handleSendMessage = async (question: string) => {
    setError(null);

    // Optimistically add user message
    const tempUserMsgId = `user-${Date.now()}`;
    const userMsg: ChatMessage = {
      id: tempUserMsgId,
      role: "user",
      content: question,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const response = await sendChatMessage({
        question,
        conversation_id: activeConvId,
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
      });

      // Update active conversation ID if this was a new conversation
      if (!activeConvId && response.conversation_id) {
        setActiveConvId(response.conversation_id);
        window.history.replaceState(null, "", `/?c=${response.conversation_id}`);
        setRefreshTrigger((prev) => prev + 1);
      }

      // Add assistant response
      const assistantMsg: ChatMessage = {
        id: `asst-${Date.now()}`,
        role: "assistant",
        content: response.answer,
        citations: response.citations || [],
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setError(err.message || "Failed to generate answer. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleNewChat = () => {
    setActiveConvId(null);
    setMessages([]);
    setError(null);
    router.push("/");
  };

  return (
    <AppLayout
      activeConversationId={activeConvId}
      onNewChat={handleNewChat}
      refreshTrigger={refreshTrigger}
    >
      <div className="flex-1 flex flex-col h-full overflow-hidden">
        <ChatMessagesList
          messages={messages}
          loading={loading}
          onSelectPrompt={(prompt) => handleSendMessage(prompt)}
          error={error}
        />

        <ChatInputBar
          onSendMessage={handleSendMessage}
          loading={loading}
          documents={documents}
          selectedDocIds={selectedDocIds}
          onScopeChange={(ids) => setSelectedDocIds(ids)}
        />
      </div>
    </AppLayout>
  );
}

export default function HomePage() {
  return (
    <Suspense fallback={<div className="h-screen bg-canvas" />}>
      <ChatContent />
    </Suspense>
  );
}
