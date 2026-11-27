import { apiClient } from "./api-client";
import {
  ConversationListResponse,
  ConversationDetailResponse,
  ConversationDeleteResponse,
} from "../types/conversation";

export async function listConversations(): Promise<ConversationListResponse> {
  return apiClient<ConversationListResponse>("/api/conversations", {
    method: "GET",
  });
}

export async function getConversation(
  conversationId: string
): Promise<ConversationDetailResponse> {
  return apiClient<ConversationDetailResponse>(`/api/conversations/${conversationId}`, {
    method: "GET",
  });
}

export async function deleteConversation(
  conversationId: string
): Promise<ConversationDeleteResponse> {
  return apiClient<ConversationDeleteResponse>(`/api/conversations/${conversationId}`, {
    method: "DELETE",
  });
}
