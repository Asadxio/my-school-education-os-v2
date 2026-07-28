import { ApiResponse } from "./types"
import { enterpriseFetch } from "../api-client"

export interface CalendarEvent {
  id: string
  title: string
  description?: string
  start_date: string
  end_date: string
  category: "Academic" | "Exam" | "Meeting" | "Event" | "Transport" | "Hostel" | "Holiday"
  recurrence?: "none" | "daily" | "weekly" | "monthly"
}

export const calendarApi = {
  // GET /api/v1/calendar/events
  getEvents: async (campusId: string = "default_campus"): Promise<ApiResponse<CalendarEvent[]>> => {
    // Flag classification: "Requires Live Backend API"
    return enterpriseFetch<CalendarEvent[]>(`/api/v1/calendar/events?campus_id=${campusId}`)
  },

  // POST /api/v1/calendar/events
  createEvent: async (event: Omit<CalendarEvent, "id">): Promise<ApiResponse<CalendarEvent>> => {
    return enterpriseFetch<CalendarEvent>("/api/v1/calendar/events", {
      method: "POST",
      body: JSON.stringify(event),
    })
  },

  // PUT /api/v1/calendar/events/{id}
  updateEvent: async (id: string, event: Partial<CalendarEvent>): Promise<ApiResponse<CalendarEvent>> => {
    return enterpriseFetch<CalendarEvent>(`/api/v1/calendar/events/${id}`, {
      method: "PUT",
      body: JSON.stringify(event),
    })
  },

  // DELETE /api/v1/calendar/events/{id}
  deleteEvent: async (id: string): Promise<ApiResponse<{ success: boolean }>> => {
    return enterpriseFetch<{ success: boolean }>(`/api/v1/calendar/events/${id}`, {
      method: "DELETE",
    })
  },
}
