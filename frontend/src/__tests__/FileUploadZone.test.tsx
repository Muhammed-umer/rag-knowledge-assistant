import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { FileUploadZone } from "@/components/documents/FileUploadZone";
import * as docApi from "@/lib/document-api";

vi.mock("@/lib/document-api", () => ({
  uploadDocument: vi.fn(),
}));

describe("FileUploadZone Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders upload zone prompt and accept types", () => {
    render(<FileUploadZone onUploadSuccess={vi.fn()} />);
    expect(screen.getByText(/Click to upload or drag and drop your PDF/i)).toBeInTheDocument();
    expect(screen.getByText(/Max 25MB/i)).toBeInTheDocument();
  });

  it("rejects non-PDF files with friendly error message", async () => {
    render(<FileUploadZone onUploadSuccess={vi.fn()} />);
    const file = new File(["dummy content"], "invoice.docx", { type: "application/msword" });

    const input = document.querySelector('input[type="file"]')!;
    expect(input).toBeTruthy();

    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText("Only PDF (.pdf) documents are supported.")).toBeInTheDocument();
    });
    expect(docApi.uploadDocument).not.toHaveBeenCalled();
  });

  it("rejects empty files with 0 bytes", async () => {
    render(<FileUploadZone onUploadSuccess={vi.fn()} />);
    const file = new File([], "empty.pdf", { type: "application/pdf" });

    const input = document.querySelector('input[type="file"]')!;
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText("The selected file is empty (0 bytes).")).toBeInTheDocument();
    });
    expect(docApi.uploadDocument).not.toHaveBeenCalled();
  });

  it("rejects files exceeding maximum size limit", async () => {
    render(<FileUploadZone onUploadSuccess={vi.fn()} maxSizeMB={1} />);
    // Create 2MB file
    const content = new Uint8Array(2 * 1024 * 1024);
    const file = new File([content], "large.pdf", { type: "application/pdf" });

    const input = document.querySelector('input[type="file"]')!;
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText(/exceeds maximum allowed limit of 1MB/i)).toBeInTheDocument();
    });
    expect(docApi.uploadDocument).not.toHaveBeenCalled();
  });

  it("successfully uploads valid PDF and calls onUploadSuccess", async () => {
    const mockSuccess = vi.fn();
    (docApi.uploadDocument as any).mockResolvedValueOnce({
      document: {
        id: "doc-123",
        filename: "annual_report.pdf",
        chunk_count: 14,
        status: "completed",
      },
    });

    render(<FileUploadZone onUploadSuccess={mockSuccess} />);
    const file = new File(["%PDF-1.4 mock content"], "annual_report.pdf", { type: "application/pdf" });

    const input = document.querySelector('input[type="file"]')!;
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText(/Successfully ingested "annual_report.pdf" \(14 chunks created\)/i)).toBeInTheDocument();
    });
    expect(mockSuccess).toHaveBeenCalledTimes(1);
  });

  it("displays server error message when upload fails", async () => {
    (docApi.uploadDocument as any).mockRejectedValueOnce(
      new Error("PDF is scanned or has no selectable text.")
    );

    render(<FileUploadZone onUploadSuccess={vi.fn()} />);
    const file = new File(["%PDF-1.4 scanned"], "scanned.pdf", { type: "application/pdf" });

    const input = document.querySelector('input[type="file"]')!;
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText("PDF is scanned or has no selectable text.")).toBeInTheDocument();
    });
  });
});
