"use client";

import React, { useState, useRef, useEffect } from "react";
import { ArrowUp, Loader2 } from "lucide-react";
import { DocumentScopeSelector } from "./DocumentScopeSelector";
import { DocumentItem } from "@/types/document";

interface ChatInputBarProps {
  onSendMessage: (question: string) => Promise<void>;
  loading: boolean;
  documents: DocumentItem[];
  selectedDocIds: string[];
  onScopeChange: (ids: string[]) => void;
}

export function ChatInputBar({
  onSendMessage,
  loading,
  documents,
  selectedDocIds,
  onScopeChange,
}: ChatInputBarProps) {
  const [input, setInput] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!loading && textareaRef.current) {
      textareaRef.current.focus();
    }
  }, [loading]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleSubmit = async () => {
    const trimmed = input.trim();
    if (!trimmed || loading) return;

    setInput("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
    await onSendMessage(trimmed);
  };

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    // Auto-expand up to 160px
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  };

  return (
    <div className="p-4 bg-canvas/80 border-t border-line/80">
      <div className="max-w-4xl mx-auto space-y-2.5">
        {/* Scope selector bar */}
        <div className="flex items-center justify-between">
          <DocumentScopeSelector
            documents={documents}
            selectedDocIds={selectedDocIds}
            onChange={onScopeChange}
            disabled={loading}
          />
          <span className="text-[11px] text-muted hidden sm:inline">
            Press <kbd className="px-1.5 py-0.5 rounded bg-hover text-muted border border-hover">Enter</kbd> to send, <kbd className="px-1.5 py-0.5 rounded bg-hover text-muted border border-hover">Shift+Enter</kbd> for newline
          </span>
        </div>

        {/* Textarea Box */}
        <div className="relative flex items-end gap-2 bg-surface border border-line rounded-2xl p-2.5 focus-within:border-accent/80 focus-within:ring-1 focus-within:ring-accent/40 transition shadow-sm">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            disabled={loading}
            placeholder="Ask a question about your uploaded documents..."
            className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder-muted resize-none outline-none max-h-40 min-h-[24px] py-1 px-1.5 leading-relaxed"
          />

          <button
            type="button"
            onClick={handleSubmit}
            disabled={loading || !input.trim()}
            className="p-3.5 rounded-xl bg-accent hover:bg-accent-strong text-white disabled:opacity-40 disabled:hover:bg-accent disabled:cursor-not-allowed transition shrink-0 shadow-sm"
            aria-label="Send message"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <ArrowUp className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
