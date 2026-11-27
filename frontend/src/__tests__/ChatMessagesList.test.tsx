import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { ChatMessagesList } from "@/components/chat/ChatMessagesList";
import { ChatMessage } from "@/types/chat";

// Mock scrollIntoView for jsdom
window.HTMLElement.prototype.scrollIntoView = vi.fn();

describe("ChatMessagesList Component", () => {
  it("renders empty state with suggestion prompt ideas when messages list is empty", () => {
    const onSelectPromptMock = vi.fn();
    render(
      <ChatMessagesList
        messages={[]}
        loading={false}
        onSelectPrompt={onSelectPromptMock}
      />
    );

    expect(screen.getByText("Ask Questions About Your Documents")).toBeInTheDocument();
    expect(screen.getByText(/What is the overall architecture described in the documents\?/i)).toBeInTheDocument();

    // Click suggestion prompt
    fireEvent.click(screen.getByText(/What is the overall architecture described in the documents\?/i));
    expect(onSelectPromptMock).toHaveBeenCalledWith(
      "What is the overall architecture described in the documents?"
    );
  });

  it("renders user and assistant messages with citations", () => {
    const messages: ChatMessage[] = [
      {
        id: "msg-1",
        role: "user",
        content: "What database is used?",
        created_at: "2026-11-26T12:00:00Z",
      },
      {
        id: "msg-2",
        role: "assistant",
        content: "The application uses PostgreSQL with pgvector extension.",
        citations: [
          {
            chunk_id: "c-1",
            document_id: "doc-1",
            document_name: "architecture.pdf",
            page_number: 2,

            excerpt: "Supabase PostgreSQL with pgvector extension handles vector search.",
          },
        ],
        created_at: "2026-11-26T12:00:05Z",
      },
    ];

    render(<ChatMessagesList messages={messages} loading={false} />);

    expect(screen.getByText("What database is used?")).toBeInTheDocument();
    expect(
      screen.getByText("The application uses PostgreSQL with pgvector extension.")
    ).toBeInTheDocument();
    expect(screen.getByText("Verified Sources & Citations")).toBeInTheDocument();
  });

  it("renders assistant loading skeleton indicator while awaiting response", () => {
    const messages: ChatMessage[] = [
      {
        id: "msg-1",
        role: "user",
        content: "Explain vector search.",
        created_at: "2026-11-26T12:00:00Z",
      },
    ];

    render(<ChatMessagesList messages={messages} loading={true} />);

    expect(screen.getByText("Retrieving chunks & generating grounded answer...")).toBeInTheDocument();
  });

  it("displays error banner when error prop is provided", () => {
    const messages: ChatMessage[] = [
      {
        id: "msg-1",
        role: "user",
        content: "What is RAG?",
        created_at: "2026-11-26T12:00:00Z",
      },
    ];

    render(
      <ChatMessagesList
        messages={messages}
        loading={false}
        error="OpenRouter service temporarily unavailable"
      />
    );

    expect(screen.getByText("OpenRouter service temporarily unavailable")).toBeInTheDocument();
  });
});


it("announces a conversation history error when there are no messages", () => {
  render(<ChatMessagesList messages={[]} loading={false} error="Could not load conversation history." />);
  expect(screen.getByRole("alert")).toHaveTextContent("Could not load conversation history.");
});
