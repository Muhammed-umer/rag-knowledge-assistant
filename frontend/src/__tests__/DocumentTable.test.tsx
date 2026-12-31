import React from "react";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { DocumentTable } from "@/components/documents/DocumentTable";
import { DocumentItem } from "@/types/document";

const mockDocuments: DocumentItem[] = [
  {
    id: "doc-1",
    user_id: "test-user",
    storage_path: "test/document.pdf",
    filename: "system_architecture.pdf",
    file_size: 1048576, // 1 MB
    status: "completed",
    chunk_count: 12,
    created_at: "2026-11-26T12:00:00Z",
  },
  {
    id: "doc-2",
    user_id: "test-user",
    storage_path: "test/document.pdf",
    filename: "user_guide.pdf",
    file_size: 524288, // 512 KB
    status: "processing",
    chunk_count: 0,
    created_at: "2026-11-26T12:30:00Z",
  },
  {
    id: "doc-3",
    user_id: "test-user",
    storage_path: "test/document.pdf",
    filename: "corrupt_data.pdf",
    file_size: 2048,
    status: "failed",
    chunk_count: 0,
    created_at: "2026-11-26T12:45:00Z",
  },
];

describe("DocumentTable Component", () => {
  it("renders empty state when there are no documents", () => {
    render(
      <DocumentTable
        documents={[]}
        loading={false}
        onDelete={vi.fn()}
        onSelectDocument={vi.fn()}
      />
    );
    expect(screen.getByText("No documents uploaded yet")).toBeInTheDocument();
  });

  it("renders document list with file details and status badges", () => {
    render(
      <DocumentTable
        documents={mockDocuments}
        loading={false}
        onDelete={vi.fn()}
        onSelectDocument={vi.fn()}
      />
    );

    // Verify filenames
    expect(screen.getByText("system_architecture.pdf")).toBeInTheDocument();
    expect(screen.getByText("user_guide.pdf")).toBeInTheDocument();
    expect(screen.getByText("corrupt_data.pdf")).toBeInTheDocument();

    // Verify chunk count for completed document
    expect(screen.getByText("12")).toBeInTheDocument();

    // Verify statuses
    expect(screen.getByText("completed")).toBeInTheDocument();
    expect(screen.getByText("processing")).toBeInTheDocument();
    expect(screen.getByText("failed")).toBeInTheDocument();
  });

  it("invokes onDelete callback when deletion is confirmed", async () => {
    const onDeleteMock = vi.fn().mockResolvedValue(undefined);

    render(
      <DocumentTable
        documents={mockDocuments}
        loading={false}
        onDelete={onDeleteMock}
        onSelectDocument={vi.fn()}
      />
    );

    // Find delete buttons
    const deleteButtons = screen.getAllByTitle("Delete document");
    fireEvent.click(deleteButtons[0]);

    const dialog = screen.getByRole("alertdialog", { name: "Delete document?" });
    expect(onDeleteMock).not.toHaveBeenCalled();
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete document" }));
    await waitFor(() => {
      expect(onDeleteMock).toHaveBeenCalledWith("doc-1");
    });
  });

  it("does not invoke onDelete when user cancels confirmation", async () => {
    const onDeleteMock = vi.fn();

    render(
      <DocumentTable
        documents={mockDocuments}
        loading={false}
        onDelete={onDeleteMock}
        onSelectDocument={vi.fn()}
      />
    );

    const deleteButtons = screen.getAllByTitle("Delete document");
    fireEvent.click(deleteButtons[0]);

    fireEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(onDeleteMock).not.toHaveBeenCalled();
  });

  it("keeps deletion failures inside the dialog and allows retry", async () => {
    const onDelete = vi.fn().mockRejectedValueOnce(new Error("Please try again later.")).mockResolvedValue(undefined);
    render(<DocumentTable documents={mockDocuments} loading={false} onDelete={onDelete} onSelectDocument={vi.fn()} />);
    fireEvent.click(screen.getAllByTitle("Delete document")[0]);
    fireEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Delete document" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Please try again later.");
    expect(screen.getByRole("alertdialog")).toBeInTheDocument();
    fireEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Delete document" }));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(onDelete).toHaveBeenCalledTimes(2);
  });

  it("triggers onSelectDocument when clicking details button", () => {
    const onSelectMock = vi.fn();
    render(
      <DocumentTable
        documents={mockDocuments}
        loading={false}
        onDelete={vi.fn()}
        onSelectDocument={onSelectMock}
      />
    );

    const detailButtons = screen.getAllByTitle("View document metadata");
    fireEvent.click(detailButtons[0]);

    expect(onSelectMock).toHaveBeenCalledWith(mockDocuments[0]);
  });
});
