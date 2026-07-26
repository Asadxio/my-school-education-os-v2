import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { notificationsApi, NotificationItem } from "../lib/api"

export const notificationKeys = {
  all: ["notifications"] as const,
  list: (recipientId: string, status?: string) => [...notificationKeys.all, "list", recipientId, { status }] as const,
}

export function useNotifications(recipientId: string = "user_101", status?: string) {
  return useQuery({
    queryKey: notificationKeys.list(recipientId, status),
    queryFn: async () => {
      const res = await notificationsApi.getNotifications(recipientId, status)
      if (!res.success || !res.data) {
        // Fallback mock notifications if backend returns empty or fails (Requires Live Notification API)
        const mockNotifications: NotificationItem[] = [
          {
            id: "notif_1",
            recipient_id: recipientId,
            recipient_role: "principal",
            event_type: "fee_payment",
            title: "School Fees Collected",
            body: "A fee payment of $3,500 has been verified for Student Kyle Reese.",
            channel: "INAPP",
            status: "QUEUED",
            priority: "MEDIUM",
            category: "Finance",
            sent_at: new Date().toISOString(),
          },
          {
            id: "notif_2",
            recipient_id: recipientId,
            recipient_role: "principal",
            event_type: "exam_schedule",
            title: "Exam Schedule Released",
            body: "The final exam timetable for Grade 12 has been published.",
            channel: "INAPP",
            status: "READ",
            priority: "HIGH",
            category: "Academic",
            sent_at: new Date(Date.now() - 3600000).toISOString(),
          },
          {
            id: "notif_3",
            recipient_id: recipientId,
            recipient_role: "principal",
            event_type: "bus_delay",
            title: "Bus Route Delay Notice",
            body: "Route 4 bus is experiencing a 15-minute delay due to traffic.",
            channel: "INAPP",
            status: "QUEUED",
            priority: "LOW",
            category: "Transport",
            sent_at: new Date(Date.now() - 7200000).toISOString(),
          },
        ]
        return mockNotifications
      }
      return res.data
    },
  })
}

export function useMarkNotificationRead() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (notificationId: string) => notificationsApi.markAsRead(notificationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: notificationKeys.all })
    },
  })
}
