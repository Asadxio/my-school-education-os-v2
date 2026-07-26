import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { calendarApi, CalendarEvent } from "../lib/api"

export const calendarKeys = {
  all: ["calendar"] as const,
  events: (campusId: string) => [...calendarKeys.all, "events", campusId] as const,
}

export function useCalendarEvents(campusId: string = "default_campus") {
  return useQuery({
    queryKey: calendarKeys.events(campusId),
    queryFn: async () => {
      const res = await calendarApi.getEvents(campusId)
      if (!res.success || !res.data) {
        // Fallback mock events (Requires Live Backend API)
        const mockEvents: CalendarEvent[] = [
          {
            id: "evt_1",
            title: "Physics Term Exam",
            description: "Midterm examinations for Grades 10 to 12 Science groups.",
            start_date: new Date().toISOString().split("T")[0] + "T09:00:00",
            end_date: new Date().toISOString().split("T")[0] + "T12:00:00",
            category: "Exam",
          },
          {
            id: "evt_2",
            title: "PTA Meeting",
            description: "General body parent teacher meeting to discuss curriculum updates.",
            start_date: new Date(Date.now() + 86400000).toISOString().split("T")[0] + "T14:30:00",
            end_date: new Date(Date.now() + 86400000).toISOString().split("T")[0] + "T16:00:00",
            category: "Meeting",
          },
          {
            id: "evt_3",
            title: "Independence Day Holiday",
            description: "National public holiday. School campus remains closed.",
            start_date: new Date(Date.now() - 172800000).toISOString().split("T")[0] + "T00:00:00",
            end_date: new Date(Date.now() - 172800000).toISOString().split("T")[0] + "T23:59:59",
            category: "Holiday",
          },
          {
            id: "evt_4",
            title: "Hostel Warden Weekly Review",
            description: "Safety review and general maintenance inspection of hostels.",
            start_date: new Date().toISOString().split("T")[0] + "T17:00:00",
            end_date: new Date().toISOString().split("T")[0] + "T18:30:00",
            category: "Hostel",
          },
        ]
        return mockEvents
      }
      return res.data
    },
  })
}

export function useCreateCalendarEvent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (event: Omit<CalendarEvent, "id">) => calendarApi.createEvent(event),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: calendarKeys.all })
    },
  })
}

export function useUpdateCalendarEvent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (variables: { id: string; event: Partial<CalendarEvent> }) =>
      calendarApi.updateEvent(variables.id, variables.event),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: calendarKeys.all })
    },
  })
}

export function useDeleteCalendarEvent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => calendarApi.deleteEvent(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: calendarKeys.all })
    },
  })
}
