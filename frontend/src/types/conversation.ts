import { Citation } from "./chat";

export interface ConversationItem {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at?: string | null;
  message_count?: number;
}

export interface ConversationListResponse {
  items: ConversationItem[];
  total: number;
}

export interface MessageItem {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations?: Citation[];
  created_at: string;
}

export interface ConversationDetailResponse {
  conversation: ConversationItem;
  messages: MessageItem[];
}

export interface ConversationDeleteResponse {
  id: string;
  deleted: boolean;
  message: string;
}
