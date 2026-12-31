"use client";

import React, { useState, useEffect, Suspense } from "react";
import { AppLayout } from "@/components/layout/AppLayout";
import { FileUploadZone } from "@/components/documents/FileUploadZone";
import { DocumentTable } from "@/components/documents/DocumentTable";
import { DocumentDetailModal } from "@/components/documents/DocumentDetailModal";
import { listDocuments, deleteDocument } from "@/lib/document-api";
import { DocumentItem } from "@/types/document";
import { Files, RefreshCw, AlertCircle } from "lucide-react";

function DocumentsContent() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);

  const fetchDocs = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await listDocuments();
      setDocuments(res.items || []);
    } catch (err: any) {
      setError(err.message || "Failed to load documents from backend.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleDelete = async (id: string) => {
    // The table's confirmation dialog displays failures and offers a retry.
    await deleteDocument(id);
    setDocuments((prev) => prev.filter((d) => d.id !== id));
    setSelectedDoc((previous) => previous?.id === id ? null : previous);
  };

  return (
    <AppLayout>
      <div className="flex-1 overflow-y-auto p-4 sm:p-6 md:p-8 space-y-8 max-w-5xl w-full mx-auto">
        {/* Page Header */}
        <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-line">
          <div>
            <h1 className="text-2xl font-bold text-ink flex items-center gap-2.5">
              <Files className="w-6 h-6 text-accent" />
              Document Management
            </h1>
            <p className="text-xs text-muted mt-1">
              Upload PDF files to parse text, build pgvector embeddings, and ground assistant responses.
            </p>
          </div>
          <button
            onClick={fetchDocs}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-hover hover:bg-hover text-ink text-xs font-semibold border border-hover transition self-start sm:self-auto"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-accent" : ""}`} />
            Refresh
          </button>
        </header>

        {/* Global Error Banner */}
        {error && (
          <div className="flex items-start gap-3 p-4 rounded-xl bg-danger-soft/40 border border-danger-line/60 text-danger text-xs animate-in fade-in">
            <AlertCircle className="w-5 h-5 text-danger shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Backend Communication Error</p>
              <p className="text-muted mt-0.5">{error}</p>
            </div>
          </div>
        )}

        {/* Upload Card */}
        <section className="space-y-3">
          <h2 className="text-sm font-bold text-ink">Upload New PDF</h2>
          <FileUploadZone onUploadSuccess={fetchDocs} />
        </section>

        {/* Document List Section */}
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-ink">
              Uploaded Documents ({documents.length})
            </h2>
          </div>
          <DocumentTable
            documents={documents}
            loading={loading}
            onDelete={handleDelete}
            onSelectDocument={(doc) => setSelectedDoc(doc)}
          />
        </section>

        {/* Detail Modal */}
        <DocumentDetailModal
          document={selectedDoc}
          onClose={() => setSelectedDoc(null)}
        />
      </div>
    </AppLayout>
  );
}

export default function DocumentsPage() {
  return (
    <Suspense fallback={<div className="h-screen bg-canvas" />}>
      <DocumentsContent />
    </Suspense>
  );
}
