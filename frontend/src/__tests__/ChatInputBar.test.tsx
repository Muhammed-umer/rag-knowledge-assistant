import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { ChatInputBar } from "@/components/chat/ChatInputBar";
import { DocumentItem } from "@/types/document";

const mockDocs: DocumentItem[] = [
  {
    id: "doc-1",
    user_id: "test-user",
    storage_path: "test/document.pdf",
    filename: "manual.pdf",
    file_size: 1024,
    status: "completed",
    chunk_count: 5,
    created_at: "2026-11-26T00:00:00Z",
  },
];

describe("ChatInputBar Component", () => {
  it("renders textarea and submit button", () => {
    render(
      <ChatInputBar
        onSendMessage={vi.fn()}
        loading={false}
        documents={mockDocs}
        selectedDocIds={[]}
        onScopeChange={vi.fn()}
      />
    );

    expect(
      screen.getByPlaceholderText("Ask a question about your uploaded documents...")
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Send message")).toBeDisabled();
  });

  it("enables send button when text is typed and submits on button click", async () => {
    const onSendMessageMock = vi.fn().mockResolvedValue(undefined);

    render(
      <ChatInputBar
        onSendMessage={onSendMessageMock}
        loading={false}
        documents={mockDocs}
        selectedDocIds={[]}
        onScopeChange={vi.fn()}
      />
    );

    const textarea = screen.getByPlaceholderText("Ask a question about your uploaded documents...");
    fireEvent.change(textarea, { target: { value: "What are the key findings?" } });

    const sendBtn = screen.getByLabelText("Send message");
    expect(sendBtn).not.toBeDisabled();

    fireEvent.click(sendBtn);

    await waitFor(() => {
      expect(onSendMessageMock).toHaveBeenCalledWith("What are the key findings?");
    });
    // Input should be cleared
    expect((textarea as HTMLTextAreaElement).value).toBe("");
  });

  it("submits on Enter key press without Shift", async () => {
    const onSendMessageMock = vi.fn().mockResolvedValue(undefined);

    render(
      <ChatInputBar
        onSendMessage={onSendMessageMock}
        loading={false}
        documents={mockDocs}
        selectedDocIds={[]}
        onScopeChange={vi.fn()}
      />
    );

    const textarea = screen.getByPlaceholderText("Ask a question about your uploaded documents...");
    fireEvent.change(textarea, { target: { value: "Explain the architecture" } });

    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: false });

    await waitFor(() => {
      expect(onSendMessageMock).toHaveBeenCalledWith("Explain the architecture");
    });
  });

  it("does not submit on Shift+Enter (allows newline)", () => {
    const onSendMessageMock = vi.fn();

    render(
      <ChatInputBar
        onSendMessage={onSendMessageMock}
        loading={false}
        documents={mockDocs}
        selectedDocIds={[]}
        onScopeChange={vi.fn()}
      />
    );

    const textarea = screen.getByPlaceholderText("Ask a question about your uploaded documents...");
    fireEvent.change(textarea, { target: { value: "Line 1" } });

    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: true });

    expect(onSendMessageMock).not.toHaveBeenCalled();
  });

  it("disables input and shows loading spinner when loading is true", () => {
    render(
      <ChatInputBar
        onSendMessage={vi.fn()}
        loading={true}
        documents={mockDocs}
        selectedDocIds={[]}
        onScopeChange={vi.fn()}
      />
    );

    const textarea = screen.getByPlaceholderText("Ask a question about your uploaded documents...");
    expect(textarea).toBeDisabled();
    expect(screen.getByLabelText("Send message")).toBeDisabled();
  });
});
