export type DocumentStatus = "pending" | "uploading" | "processing" | "completed" | "failed";

export interface DocumentItem {
  id: string;
  user_id: string;
  filename: string;
  storage_path: string;
  file_size: number;
  status: DocumentStatus;
  error_message?: string | null;
  chunk_count?: number;
  created_at: string;
  updated_at?: string | null;
}

export interface DocumentListResponse {
  items: DocumentItem[];
  total: number;
}

export interface DocumentUploadResponse {
  document: DocumentItem;
  message: string;
}

export interface DocumentDeleteResponse {
  id: string;
  deleted: boolean;
  message: string;
}
