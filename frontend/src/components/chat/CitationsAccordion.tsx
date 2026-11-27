"use client";

import React, { useState } from "react";
import { ChevronDown, ChevronUp, FileText, Bookmark, Quote } from "lucide-react";
import { Citation } from "@/types/chat";

interface CitationsAccordionProps {
  citations?: Citation[];
}

export function CitationsAccordion({ citations }: CitationsAccordionProps) {
  const [isOpen, setIsOpen] = useState(false);

  if (!citations || citations.length === 0) {
    return null;
  }

  return (
    <div className="mt-3 pt-3 border-t border-line/60 w-full">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center justify-between w-full text-xs font-semibold text-muted hover:text-ink transition py-1 group"
      >
        <span className="flex items-center gap-1.5">
          <Bookmark className="w-3.5 h-3.5 text-accent group-hover:text-accent-strong" />
          <span>Verified Sources & Citations</span>
          <span className="px-1.5 py-0.5 rounded-full bg-hover text-[10px] text-accent-strong border border-hover">
            {citations.length}
          </span>
        </span>
        {isOpen ? (
          <ChevronUp className="w-4 h-4 text-muted" />
        ) : (
          <ChevronDown className="w-4 h-4 text-muted" />
        )}
      </button>

      {isOpen && (
        <div className="mt-2.5 space-y-2.5 animate-in fade-in slide-in-from-top-1 duration-150">
          {citations.map((cite, index) => (
            <div
              key={`${cite.chunk_id}-${index}`}
              className="bg-canvas/70 border border-line/80 rounded-xl p-3 text-xs space-y-1.5"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 font-medium text-ink truncate">
                  <FileText className="w-3.5 h-3.5 text-accent shrink-0" />
                  <span className="truncate" title={cite.document_name}>
                    {cite.document_name}
                  </span>
                </div>
                <span className="shrink-0 px-2 py-0.5 rounded-md bg-accent-soft/60 text-accent-strong border border-accent-line/60 text-[10px] font-semibold">
                  Page {cite.page_number}
                </span>
              </div>

              <div className="text-muted italic text-[11px] leading-relaxed bg-surface/60 p-2 rounded-lg border border-line/50 flex gap-2">
                <Quote className="w-3.5 h-3.5 text-muted shrink-0 mt-0.5" />
                <span>{cite.excerpt}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
