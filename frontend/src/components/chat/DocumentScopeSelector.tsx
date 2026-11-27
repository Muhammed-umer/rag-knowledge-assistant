"use client";

import React, { useState, useRef, useEffect } from "react";
import { Files, ChevronDown, Check } from "lucide-react";
import { DocumentItem } from "@/types/document";

interface DocumentScopeSelectorProps {
  documents: DocumentItem[];
  selectedDocIds: string[];
  onChange: (ids: string[]) => void;
  disabled?: boolean;
}

export function DocumentScopeSelector({
  documents,
  selectedDocIds,
  onChange,
  disabled = false,
}: DocumentScopeSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const completedDocs = documents.filter((d) => d.status === "completed");

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const toggleDoc = (id: string) => {
    if (selectedDocIds.includes(id)) {
      onChange(selectedDocIds.filter((item) => item !== id));
    } else {
      onChange([...selectedDocIds, id]);
    }
  };

  return (
    <div className="relative inline-block text-xs" ref={dropdownRef}>
      <button
        type="button"
        aria-expanded={isOpen}
        disabled={disabled || completedDocs.length === 0}
        onClick={() => setIsOpen(!isOpen)}
        className={`flex items-center gap-2 px-3 py-1.5 rounded-xl border transition ${
          selectedDocIds.length > 0
            ? "bg-accent-soft/60 border-accent-strong/80 text-accent-strong"
            : "bg-surface border-line text-ink hover:bg-hover"
        } ${disabled ? "opacity-50 cursor-not-allowed" : ""}`}
      >
        <Files className="w-3.5 h-3.5 text-accent" />
        <span className="font-medium">
          {selectedDocIds.length === 0
            ? "Search Scope: All Documents"
            : `Scope: ${selectedDocIds.length} Document${selectedDocIds.length > 1 ? "s" : ""}`}
        </span>

        <ChevronDown className="w-3.5 h-3.5 text-muted" />
      </button>

      {isOpen && (
        <div className="absolute bottom-full left-0 mb-2 w-72 max-w-[calc(100vw-2rem)] bg-surface border border-line rounded-2xl p-2 shadow-2xl z-40 max-h-60 overflow-y-auto space-y-1 animate-in fade-in">
          <div className="px-2 py-1.5 text-[11px] font-semibold text-muted border-b border-line flex items-center justify-between">
            <span>Filter by Document</span>
            <span className="text-[10px] text-muted">
              {completedDocs.length} available
            </span>
          </div>

          <button
            type="button"
            onClick={() => {
              onChange([]);
              setIsOpen(false);
            }}
            className={`flex w-full min-h-10 items-center justify-between px-2.5 py-1.5 rounded-lg cursor-pointer transition ${
              selectedDocIds.length === 0
                ? "bg-accent/20 text-accent-strong font-medium"
                : "text-ink hover:bg-hover"
            }`}
          >
            <span className="truncate">All Documents (Default)</span>
            {selectedDocIds.length === 0 && <Check className="w-3.5 h-3.5 text-accent" />}
          </button>

          {completedDocs.map((doc) => {
            const isSelected = selectedDocIds.includes(doc.id);
            return (
              <button
                type="button"
                aria-pressed={isSelected}
                key={doc.id}
                onClick={() => toggleDoc(doc.id)}
                className={`flex w-full min-h-10 items-center justify-between px-2.5 py-1.5 rounded-lg cursor-pointer transition ${
                  isSelected
                    ? "bg-accent/20 text-accent-strong font-medium"
                    : "text-ink hover:bg-hover"
                }`}
              >
                <span className="truncate pr-2" title={doc.filename}>
                  {doc.filename}
                </span>
                {isSelected && <Check className="w-3.5 h-3.5 text-accent shrink-0" />}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
