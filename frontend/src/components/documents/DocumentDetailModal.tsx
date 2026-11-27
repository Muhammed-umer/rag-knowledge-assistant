"use client";

import React, { useEffect, useRef } from "react";
import { X, FileText, Calendar, HardDrive, Layers, AlertCircle, CheckCircle, Clock } from "lucide-react";
import { DocumentItem } from "@/types/document";

interface DocumentDetailModalProps {
  document: DocumentItem | null;
  onClose: () => void;
}

export function DocumentDetailModal({ document, onClose }: DocumentDetailModalProps) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (document && !dialog.current?.open) dialog.current?.showModal();
  }, [document]);

  if (!document) return null;

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  const formatDate = (dateStr: string) => {
    try {
      return new Date(dateStr).toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <dialog
      ref={dialog}
      aria-labelledby="document-detail-title"
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      className="w-[calc(100%-2rem)] max-w-lg max-h-[calc(100dvh-2rem)] overflow-y-auto rounded-2xl bg-surface text-ink backdrop:bg-black/40"
    >
      <div className="bg-surface border border-line rounded-2xl w-full max-w-lg p-4 sm:p-6 relative space-y-5">
        {/* Header */}
        <div className="flex items-start justify-between">
          <div className="flex min-w-0 items-center gap-3">
            <div className="p-2.5 rounded-xl bg-accent/10 border border-accent/20 text-accent">
              <FileText className="w-6 h-6" />
            </div>
            <div className="min-w-0">
              <h3 id="document-detail-title" className="text-base font-bold text-ink truncate max-w-xs">
                {document.filename}
              </h3>
              <p className="text-xs text-muted">Document Metadata & Ingestion Details</p>
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="Close document details"
            className="p-1 rounded-lg text-muted hover:text-ink hover:bg-hover transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Status Banner */}
        <div
          className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-medium border ${
            document.status === "completed"
              ? "bg-success-soft/40 text-success border-success-line/60"
              : document.status === "failed"
              ? "bg-danger-soft/40 text-danger border-danger-line/60"
              : "bg-warning-soft/40 text-warning border-warning-line/60"
          }`}
        >
          {document.status === "completed" ? (
            <CheckCircle className="w-4 h-4 text-success shrink-0" />
          ) : document.status === "failed" ? (
            <AlertCircle className="w-4 h-4 text-danger shrink-0" />
          ) : (
            <Clock className="w-4 h-4 text-warning shrink-0" />
          )}
          <span>Status: {document.status.toUpperCase()}</span>
        </div>

        {/* Metadata Grid */}
        <div className="space-y-3 text-xs bg-canvas/60 rounded-xl p-4 border border-line/60 divide-y divide-line/50">
          <div className="flex items-center justify-between pb-2">
            <span className="text-muted flex items-center gap-2">
              <Layers className="w-3.5 h-3.5" /> Chunk Count
            </span>
            <span className="font-semibold text-ink">
              {document.chunk_count || 0} chunks (768-dim)
            </span>
          </div>

          <div className="flex items-center justify-between py-2">
            <span className="text-muted flex items-center gap-2">
              <HardDrive className="w-3.5 h-3.5" /> File Size
            </span>
            <span className="font-semibold text-ink">
              {formatBytes(document.file_size)}
            </span>
          </div>

          <div className="flex items-center justify-between py-2">
            <span className="text-muted flex items-center gap-2">
              <Calendar className="w-3.5 h-3.5" /> Ingested Date
            </span>
            <span className="font-semibold text-ink">
              {formatDate(document.created_at)}
            </span>
          </div>

          <div className="py-2 space-y-1">
            <span className="text-muted block">Storage Path:</span>
            <span className="font-mono text-[11px] text-ink break-all block bg-surface p-2 rounded-lg border border-line">
              {document.storage_path}
            </span>
          </div>

          <div className="pt-2 space-y-1">
            <span className="text-muted block">Document ID:</span>
            <span className="font-mono text-[11px] text-muted break-all block">
              {document.id}
            </span>
          </div>
        </div>

        {/* Error message if any */}
        {document.error_message && (
          <div className="p-3 rounded-xl bg-danger-soft/30 border border-danger-line/50 text-danger text-xs">
            <span className="font-semibold block mb-0.5">Ingestion Error Details:</span>
            {document.error_message}
          </div>
        )}

        {/* Close Button */}
        <div className="flex justify-end pt-2">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-hover hover:bg-hover text-ink text-xs font-semibold transition"
          >
            Close
          </button>
        </div>
      </div>
    </dialog>
  );
}
