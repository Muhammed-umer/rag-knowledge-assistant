"use client";

import React, { useState } from "react";
import {
  FileText,
  Trash2,
  Info,
  CheckCircle,
  AlertCircle,
  Clock,
  Loader2,
  Layers,
} from "lucide-react";
import { DocumentItem } from "@/types/document";
import { ConfirmationDialog } from "@/components/ui/ConfirmationDialog";

interface DocumentTableProps {
  documents: DocumentItem[];
  loading: boolean;
  onDelete: (id: string) => Promise<void>;
  onSelectDocument: (doc: DocumentItem) => void;
}

export function DocumentTable({
  documents,
  loading,
  onDelete,
  onSelectDocument,
}: DocumentTableProps) {
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<DocumentItem | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  const formatDate = (dateStr: string) => {
    try {
      return new Date(dateStr).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
      });
    } catch {
      return dateStr;
    }
  };

  const handleDelete = async () => {
    if (!pendingDelete || deletingId) return;
    try {
      setDeleteError(null);
      setDeletingId(pendingDelete.id);
      await onDelete(pendingDelete.id);
      setPendingDelete(null);
    } catch (err: any) {
      setDeleteError(err.message || "Couldn't delete this document. Please try again.");
    } finally {
      setDeletingId(null);
    }
  };

  if (loading && documents.length === 0) {
    return (
      <div className="py-16 text-center text-muted flex flex-col items-center justify-center gap-2">
        <Loader2 className="w-6 h-6 animate-spin text-accent" />
        <span className="text-sm">Loading uploaded documents...</span>
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="py-14 text-center border border-line rounded-2xl bg-surface/30 p-8 space-y-2">
        <div className="w-12 h-12 rounded-2xl bg-hover text-muted flex items-center justify-center mx-auto">
          <FileText className="w-6 h-6" />
        </div>
        <h4 className="text-sm font-semibold text-ink">No documents uploaded yet</h4>
        <p className="text-xs text-muted max-w-sm mx-auto">
          Upload your PDF files using the box above to extract text, create vector embeddings, and start asking grounded questions.
        </p>
      </div>
    );
  }

  return (
    <>
    <div className="border border-line rounded-2xl overflow-hidden bg-surface/50 shadow-sm">
      <div className="overflow-x-auto">
        <table className="w-full table-fixed xl:table-auto text-left text-xs">
          <thead className="bg-surface/90 border-b border-line text-muted uppercase tracking-wider font-semibold">
            <tr>
              <th className="py-3 px-4">Document</th>
              <th className="hidden xl:table-cell py-3 px-4">Size</th>
              <th className="w-24 xl:w-auto py-3 px-2 sm:px-4">Status</th>
              <th className="hidden xl:table-cell py-3 px-4">Chunks</th>
              <th className="hidden xl:table-cell py-3 px-4">Uploaded</th>
              <th className="w-24 xl:w-auto py-3 px-2 sm:px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line/60 text-ink">
            {documents.map((doc) => {
              const isDeleting = deletingId === doc.id;
              return (
                <tr
                  key={doc.id}
                  className="hover:bg-hover/40 transition group"
                >
                  <td className="py-3.5 px-4 font-medium text-ink">
                    <div className="flex items-center gap-2.5 max-w-xs sm:max-w-md truncate">
                      <FileText className="w-4 h-4 text-accent shrink-0" />
                      <span className="truncate" title={doc.filename}>
                        {doc.filename}
                      </span>
                    </div>
                  </td>

                  <td className="hidden xl:table-cell py-3.5 px-4 text-muted whitespace-nowrap">
                    {formatBytes(doc.file_size)}
                  </td>

                  <td className="py-3.5 px-2 sm:px-4 whitespace-nowrap">
                    <span
                      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${
                        doc.status === "completed"
                          ? "bg-success-soft/40 text-success border-success-line/60"
                          : doc.status === "failed"
                          ? "bg-danger-soft/40 text-danger border-danger-line/60"
                          : "bg-warning-soft/40 text-warning border-warning-line/60"
                      }`}
                    >
                      {doc.status === "completed" ? (
                        <CheckCircle className="w-3 h-3 text-success" />
                      ) : doc.status === "failed" ? (
                        <AlertCircle className="w-3 h-3 text-danger" />
                      ) : (
                        <Clock className="w-3 h-3 text-warning animate-spin" />
                      )}
                      <span>{doc.status}</span>
                    </span>
                  </td>

                  <td className="hidden xl:table-cell py-3.5 px-4 text-muted whitespace-nowrap">
                    <span className="flex items-center gap-1">
                      <Layers className="w-3.5 h-3.5 text-muted" />
                      {doc.chunk_count || 0}
                    </span>
                  </td>

                  <td className="hidden xl:table-cell py-3.5 px-4 text-muted whitespace-nowrap">
                    {formatDate(doc.created_at)}
                  </td>

                  <td className="py-3.5 px-1 sm:px-4 text-right whitespace-nowrap">
                    <div className="flex items-center justify-end gap-1">
                      <button
                        onClick={() => onSelectDocument(doc)}
                        className="p-3 text-muted hover:text-accent-strong hover:bg-hover rounded-lg transition"
                        title="View document metadata"
                      >
                        <Info className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => { setDeleteError(null); setPendingDelete(doc); }}
                        disabled={isDeleting}
                        className="p-3 text-muted hover:text-danger hover:bg-hover rounded-lg transition"
                        title="Delete document"
                      >
                        {isDeleting ? (
                          <Loader2 className="w-4 h-4 animate-spin text-danger" />
                        ) : (
                          <Trash2 className="w-4 h-4" />
                        )}
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
    <ConfirmationDialog
      open={pendingDelete !== null}
      title="Delete document?"
      description={`This will permanently delete “${pendingDelete?.filename || "this document"}”, its stored PDF, and its searchable passages. This cannot be undone.`}
      confirmLabel="Delete document"
      busy={deletingId !== null}
      error={deleteError}
      onConfirm={handleDelete}
      onClose={() => { setPendingDelete(null); setDeleteError(null); }}
    />
    </>
  );
}
