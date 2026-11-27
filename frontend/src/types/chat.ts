export interface Citation {
  document_id: string;
  document_name: string;
  page_number: number;
  chunk_id: string;
  excerpt: string;
}

export interface RetrievalMetadata {
  chunks_retrieved: number;
  similarity_threshold: number;
  top_k: number;
}

export interface ChatRequest {
  question: string;
  conversation_id?: string | null;
  document_ids?: string[];
}

export interface ChatResponse {
  answer: string;
  conversation_id: string;
  citations: Citation[];
  retrieval: RetrievalMetadata;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations?: Citation[];
  created_at: string;
  isStreaming?: boolean;
}
