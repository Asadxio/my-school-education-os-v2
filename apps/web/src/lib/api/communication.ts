import { ApiResponse } from "./types"
import { enterpriseFetch } from "../api-client"

export interface Announcement {
  id: string
  title: string
  content: string
  author_id: string
  target_type: string
  target_id?: string
  priority: string
  status: string
  scheduled_at?: string
  expires_at?: string
}

export interface DirectMessage {
  id: string
  sender_id: string
  sender_role: string
  recipient_id: string
  recipient_role: string
  body: string
  subject?: string
  sent_at: string
}

export interface Conversation {
  id: string
  participant_name: string
  last_message?: string
  updated_at: string
}

export const communicationApi = {
  // Post announcement
  createAnnouncement: async (announcement: Omit<Announcement, "id">): Promise<ApiResponse<Announcement>> => {
    return enterpriseFetch<Announcement>("/api/v1/communication/announcements", {
      method: "POST",
      body: JSON.stringify(announcement),
    })
  },

  // Get announcements
  getAnnouncements: async (campusId: string = "default_campus"): Promise<ApiResponse<Announcement[]>> => {
    return enterpriseFetch<Announcement[]>(`/api/v1/communication/announcements?campus_id=${campusId}`)
  },

  // Send message
  sendMessage: async (message: Omit<DirectMessage, "id" | "sent_at">): Promise<ApiResponse<DirectMessage>> => {
    return enterpriseFetch<DirectMessage>("/api/v1/communication/messages", {
      method: "POST",
      body: JSON.stringify(message),
    })
  },

  // List conversations
  getConversations: async (userId: string): Promise<ApiResponse<Conversation[]>> => {
    return enterpriseFetch<Conversation[]>(`/api/v1/communication/messages/conversations/${userId}`)
  },

  // Get thread
  getThreadMessages: async (conversationId: string, userId: string): Promise<ApiResponse<DirectMessage[]>> => {
    return enterpriseFetch<DirectMessage[]>(`/api/v1/communication/messages/thread/${conversationId}?user_id=${userId}`)
  },
}
