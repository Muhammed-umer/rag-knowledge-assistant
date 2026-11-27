"use client";

import React, { useEffect, useRef } from "react";
import { Brain, User, AlertCircle, Loader2 } from "lucide-react";
import { ChatMessage } from "@/types/chat";
import { CitationsAccordion } from "./CitationsAccordion";

interface ChatMessagesListProps {
  messages: ChatMessage[];
  loading: boolean;
  onSelectPrompt?: (prompt: string) => void;
  error?: string | null;
}

export function ChatMessagesList({
  messages,
  loading,
  onSelectPrompt,
  error,
}: ChatMessagesListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  if (messages.length === 0 && !error && !loading) {
    return (
      <div className="flex-1 flex flex-col items-center overflow-y-auto p-4 md:justify-center sm:p-6 text-center max-w-xl mx-auto space-y-4 sm:space-y-6">
        <div className="p-4 rounded-2xl bg-accent/10 border border-accent/20 text-accent shadow-xl shadow-accent/5">
          <Brain className="w-8 h-8" />
        </div>

        <div className="space-y-2">
          <h2 className="text-2xl font-bold text-ink">
            Ask Questions About Your Documents
          </h2>
          <p className="text-sm text-muted leading-relaxed">
            Upload PDFs in the Documents tab, then ask questions here. Use the source excerpts to check answers against the original pages.
          </p>
        </div>

        {/* Suggestion Prompts */}
        {onSelectPrompt && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full pt-2">
            {[
              "What is the overall architecture described in the documents?",
              "Summarize the main requirements and constraints.",
              "What database models and schemas are used?",
              "Explain the key algorithms or technical approaches.",
            ].map((prompt, idx) => (
              <button
                key={idx}
                onClick={() => onSelectPrompt(prompt)}
                className="text-left p-3 rounded-xl bg-surface border border-line hover:border-accent/50 hover:bg-hover/60 text-xs text-ink transition"
              >
                <span className="line-clamp-2">{prompt}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6 max-w-4xl w-full mx-auto">
      {messages.map((msg) => {
        const isUser = msg.role === "user";
        return (
          <div
            key={msg.id}
            className={`flex items-start gap-3.5 ${
              isUser ? "flex-row-reverse" : "flex-row"
            } animate-in fade-in duration-200`}
          >
            {/* Avatar */}
            <div
              className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 border text-xs font-bold ${
                isUser
                  ? "bg-accent border-accent text-white"
                  : "bg-surface border-line text-accent shadow-sm"
              }`}
            >
              {isUser ? <User className="w-4 h-4" /> : <Brain className="w-4 h-4" />}
            </div>

            {/* Content Bubble */}
            <div
              className={`rounded-2xl p-4 max-w-[85%] sm:max-w-[78%] text-sm leading-relaxed shadow-sm ${
                isUser
                  ? "bg-accent text-white"
                  : "bg-surface/90 border border-line text-ink"
              }`}
            >
              <div className="whitespace-pre-wrap break-words">{msg.content}</div>

              {/* Citations section for Assistant answers */}
              {!isUser && msg.citations && msg.citations.length > 0 && (
                <CitationsAccordion citations={msg.citations} />
              )}
            </div>
          </div>
        );
      })}

      {/* Loading Indicator */}
      {loading && (
        <div className="flex items-start gap-3.5 animate-in fade-in">
          <div className="w-8 h-8 rounded-xl bg-surface border border-line text-accent flex items-center justify-center shrink-0">
            <Brain className="w-4 h-4" />
          </div>
          <div className="bg-surface/90 border border-line rounded-2xl px-4 py-3.5 text-xs text-muted flex items-center gap-2.5">
            <Loader2 className="w-4 h-4 animate-spin text-accent" />
            <span>Retrieving chunks & generating grounded answer...</span>
          </div>
        </div>
      )}

      {/* Global Error Banner */}
      {error && (
        <div role="alert" className="flex items-start gap-2.5 p-3 rounded-xl bg-danger-soft/40 border border-danger-line/60 text-danger text-xs">
          <AlertCircle className="w-4 h-4 text-danger shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold">Error: </span>
            {error}
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
