import { apiClient } from "./api-client";
import {
  DocumentItem,
  DocumentListResponse,
  DocumentUploadResponse,
  DocumentDeleteResponse,
} from "../types/document";

export async function uploadDocument(file: File): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return apiClient<DocumentUploadResponse>("/api/documents/upload", {
    method: "POST",
    body: formData,
  });
}

export async function listDocuments(): Promise<DocumentListResponse> {
  return apiClient<DocumentListResponse>("/api/documents", {
    method: "GET",
  });
}

export async function getDocument(documentId: string): Promise<DocumentItem> {
  return apiClient<DocumentItem>(`/api/documents/${documentId}`, {
    method: "GET",
  });
}

export async function deleteDocument(documentId: string): Promise<DocumentDeleteResponse> {
  return apiClient<DocumentDeleteResponse>(`/api/documents/${documentId}`, {
    method: "DELETE",
  });
}
