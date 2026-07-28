import { enterpriseFetch } from "../api-client"
import { ApiResponse } from "./types"

export interface NotificationItem {
  id: string
  recipient_id: string
  recipient_role: string
  event_type: string
  title: string
  body: string
  channel: string
  status: "QUEUED" | "SENT" | "READ" | "FAILED"
  scheduled_at?: string
  sent_at?: string
  priority: "HIGH" | "MEDIUM" | "LOW"
  category: "Academic" | "Finance" | "Transport" | "Hostel" | "Administration" | "System"
}

export const notificationsApi = {
  // GET /api/v1/communication/notifications/{recipient_id}
  getNotifications: async (recipientId: string, status?: string): Promise<ApiResponse<NotificationItem[]>> => {
    // Flag classification: "Requires Live Notification API" if server unavailable
    const statusQuery = status ? `?status=${status}` : ""
    return enterpriseFetch<NotificationItem[]>(`/api/v1/communication/notifications/${recipientId}${statusQuery}`)
  },

  // PATCH /api/v1/communication/notifications/{notification_id}/read
  markAsRead: async (notificationId: string): Promise<ApiResponse<NotificationItem>> => {
    return enterpriseFetch<NotificationItem>(`/api/v1/communication/notifications/${notificationId}/read`, {
      method: "PATCH",
    })
  },
}
