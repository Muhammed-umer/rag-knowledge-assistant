import { apiClient } from "./api-client";
import { ChatRequest, ChatResponse } from "../types/chat";

export async function sendChatMessage(request: ChatRequest): Promise<ChatResponse> {
  return apiClient<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify(request),
  });
}
