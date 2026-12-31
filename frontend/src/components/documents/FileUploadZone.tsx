"use client";

import React, { useState, useRef } from "react";
import { UploadCloud, FileText, AlertCircle, CheckCircle, Loader2 } from "lucide-react";
import { uploadDocument } from "@/lib/document-api";

interface FileUploadZoneProps {
  onUploadSuccess: () => void;
  maxSizeMB?: number;
}

export function FileUploadZone({
  onUploadSuccess,
  maxSizeMB = Number(process.env.NEXT_PUBLIC_MAX_UPLOAD_MB || 25),
}: FileUploadZoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const processFile = async (file: File) => {
    setError(null);
    setSuccessMsg(null);

    // 1. Extension validation
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF (.pdf) documents are supported.");
      return;
    }

    // 2. Size validation
    const maxSizeBytes = maxSizeMB * 1024 * 1024;
    if (file.size > maxSizeBytes) {
      setError(
        `File size (${(file.size / (1024 * 1024)).toFixed(1)}MB) exceeds maximum allowed limit of ${maxSizeMB}MB.`
      );
      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty (0 bytes).");
      return;
    }

    // 3. Upload and ingest
    try {
      setIsUploading(true);
      const res = await uploadDocument(file);
      setSuccessMsg(
        `Successfully ingested "${res.document.filename}" (${res.document.chunk_count || 0} chunks created).`
      );
      onUploadSuccess();
    } catch (err: any) {
      setError(err.message || "Failed to upload and ingest document.");
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (isUploading) return;

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (!isUploading) setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      processFile(e.target.files[0]);
    }
  };

  return (
    <div className="w-full space-y-3">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !isUploading && fileInputRef.current?.click()}
        onKeyDown={(event) => {
          if (!isUploading && (event.key === "Enter" || event.key === " ")) {
            event.preventDefault();
            fileInputRef.current?.click();
          }
        }}
        role="button"
        aria-label="Choose a PDF"
        aria-disabled={isUploading}
        tabIndex={isUploading ? -1 : 0}
        className={`focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center gap-3 ${
          isDragging
            ? "border-accent bg-accent/10"
            : "border-line bg-surface/60 hover:border-hover hover:bg-surface"
        } ${isUploading ? "opacity-75 cursor-not-allowed" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          onChange={handleFileChange}
          onClick={(event) => event.stopPropagation()}
          disabled={isUploading}
          className="hidden"
        />

        <div className="p-3.5 rounded-2xl bg-accent/10 border border-accent/20 text-accent">
          {isUploading ? (
            <Loader2 className="w-7 h-7 animate-spin" />
          ) : (
            <UploadCloud className="w-7 h-7" />
          )}
        </div>

        <div>
          <p role="status" className="text-sm font-semibold text-ink">
            {isUploading
              ? "Ingesting document (extracting text, chunking & embedding)..."
              : "Click to upload or drag and drop your PDF"}
          </p>
          <p className="text-xs text-muted mt-1">
            Standard PDF format • Max {maxSizeMB}MB • Preserves page numbers & creates pgvector embeddings
          </p>
        </div>
      </div>

      {/* Error Feedback */}
      {error && (
        <div role="alert" className="flex items-start gap-2.5 p-3 rounded-xl bg-danger-soft/40 border border-danger-line/60 text-danger text-xs animate-in fade-in">
          <AlertCircle className="w-4 h-4 shrink-0 text-danger mt-0.5" />
          <div className="flex-1">
            <span className="font-semibold">Upload failed: </span>
            {error}
          </div>
        </div>
      )}

      {/* Success Feedback */}
      {successMsg && (
        <div className="flex items-start gap-2.5 p-3 rounded-xl bg-success-soft/40 border border-success-line/60 text-success text-xs animate-in fade-in">
          <CheckCircle className="w-4 h-4 shrink-0 text-success mt-0.5" />
          <div className="flex-1">
            <span className="font-semibold">Success: </span>
            {successMsg}
          </div>
        </div>
      )}
    </div>
  );
}
