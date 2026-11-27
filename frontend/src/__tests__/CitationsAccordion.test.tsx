import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { CitationsAccordion } from "@/components/chat/CitationsAccordion";
import { Citation } from "@/types/chat";

const mockCitations: Citation[] = [
  {
    chunk_id: "c-1",
    document_id: "doc-1",
    document_name: "architecture_spec.pdf",
    page_number: 3,

    excerpt: "The RAG pipeline retrieves top-k chunks and formats citations with document name and page number.",
  },
  {
    chunk_id: "c-2",
    document_id: "doc-1",
    document_name: "architecture_spec.pdf",
    page_number: 4,

    excerpt: "PostgreSQL pgvector stores 768-dimensional embeddings using cosine similarity.",
  },
];

describe("CitationsAccordion Component", () => {
  it("renders nothing when citations list is empty or undefined", () => {
    const { container: c1 } = render(<CitationsAccordion citations={[]} />);
    expect(c1).toBeEmptyDOMElement();

    const { container: c2 } = render(<CitationsAccordion citations={undefined} />);
    expect(c2).toBeEmptyDOMElement();
  });

  it("renders citation count toggle button", () => {
    render(<CitationsAccordion citations={mockCitations} />);

    expect(screen.getByText("Verified Sources & Citations")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument(); // count badge
  });

  it("expands and collapses citation excerpts on click", () => {
    render(<CitationsAccordion citations={mockCitations} />);

    // Initially collapsed
    expect(screen.queryByText(/The RAG pipeline retrieves top-k chunks/i)).not.toBeInTheDocument();

    // Click to expand
    fireEvent.click(screen.getByRole("button"));

    // Excerpts visible
    expect(screen.getByText(/The RAG pipeline retrieves top-k chunks/i)).toBeInTheDocument();
    expect(screen.getByText("Page 3")).toBeInTheDocument();
    expect(screen.getByText("Page 4")).toBeInTheDocument();

    // Click to collapse
    fireEvent.click(screen.getByRole("button"));
    expect(screen.queryByText(/The RAG pipeline retrieves top-k chunks/i)).not.toBeInTheDocument();
  });
});
