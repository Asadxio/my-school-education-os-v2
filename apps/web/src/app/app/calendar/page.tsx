"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  Button,
  Badge,
  Input,
  SelectInput,
  Toast,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
} from "../../../components/ui"
import {
  CrudDrawer,
} from "../../../components/crud"
import {
  useCalendarEvents,
  useCreateCalendarEvent,
  useDeleteCalendarEvent,
} from "../../../hooks/useCalendar"
import { Calendar as CalendarIcon, Clock, Plus, Trash2, CalendarDays } from "lucide-react"

type ViewMode = "Month" | "Week" | "Day"
type EventCategory = "Exam" | "Meeting" | "Event" | "Transport" | "Hostel" | "Holiday"

const CATEGORIES: EventCategory[] = ["Exam", "Meeting", "Event", "Transport", "Hostel", "Holiday"]

export default function CalendarPage() {
  const [viewMode, setViewMode] = React.useState<ViewMode>("Month")
  const [currentDate, setCurrentDate] = React.useState(new Date())

  // Mock calendar state simulation
  const { data: events = [], isLoading } = useCalendarEvents("default_campus")
  const createMutation = useCreateCalendarEvent()
  const deleteMutation = useDeleteCalendarEvent()

  const [localEvents, setLocalEvents] = React.useState<any[]>([])
  React.useEffect(() => {
    if (events.length > 0) {
      setLocalEvents(events)
    }
  }, [events])

  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" } | null>(null)
  const [isCreateOpen, setIsCreateOpen] = React.useState(false)
  const [selectedEvent, setSelectedEvent] = React.useState<any>(null)

  // Event forms
  const [eventTitle, setEventTitle] = React.useState("")
  const [eventDesc, setEventDesc] = React.useState("")
  const [eventCategory, setEventCategory] = React.useState<EventCategory>("Exam")
  const [eventStart, setEventStart] = React.useState("")
  const [eventEnd, setEventEnd] = React.useState("")
  const [formError, setFormError] = React.useState("")

  const showToast = (message: string, type: "success" | "error" = "success") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  const handleAddEvent = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!eventTitle.trim() || !eventStart || !eventEnd) {
      setFormError("All fields marked * are required.")
      return
    }
    setFormError("")

    const newEvt = {
      title: eventTitle.trim(),
      description: eventDesc.trim(),
      category: eventCategory,
      start_date: eventStart,
      end_date: eventEnd,
    }

    try {
      await createMutation.mutateAsync(newEvt)
      setLocalEvents((prev) => [
        { id: "evt_" + Math.random().toString(36).substring(2, 9), ...newEvt },
        ...prev,
      ])
      showToast("Calendar event created", "success")
      setIsCreateOpen(false)
      resetForm()
    } catch (e) {
      showToast("Error creating event", "error")
    }
  }

  const handleDeleteEvent = async (id: string) => {
    try {
      await deleteMutation.mutateAsync(id)
      setLocalEvents((prev) => prev.filter((evt) => evt.id !== id))
      showToast("Calendar event deleted", "success")
      setSelectedEvent(null)
    } catch (err) {
      showToast("Error deleting event", "error")
    }
  }

  const resetForm = () => {
    setEventTitle("")
    setEventDesc("")
    setEventCategory("Exam")
    setEventStart("")
    setEventEnd("")
    setFormError("")
  }

  const getCategoryColor = (cat: string) => {
    switch (cat) {
      case "Exam": return "bg-red-500 text-white"
      case "Meeting": return "bg-indigo-500 text-white"
      case "Holiday": return "bg-emerald-500 text-white"
      case "Hostel": return "bg-amber-500 text-white"
      case "Transport": return "bg-cyan-500 text-white"
      default: return "bg-slate-500 text-white"
    }
  }

  return (
    <PageContainer>
      <PageHeader
        title="Calendar & Event Planner"
        description="Schedule academic semesters, configure public holidays, view hostel wardens meetings, and schedule school functions."
        actions={
          <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700" onClick={() => setIsCreateOpen(true)}>
            <Plus className="h-4 w-4 mr-2" /> Create Event
          </Button>
        }
      />

      <div className="grid gap-6 lg:grid-cols-4">
        {/* Agenda widgets */}
        <div className="space-y-6">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                <CalendarIcon className="h-4 w-4 text-indigo-500" />
                Today&apos;s Agenda
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs space-y-3 pt-2">
              {localEvents.length === 0 ? (
                <p className="text-slate-400 italic">No events scheduled for today.</p>
              ) : (
                localEvents.map((evt) => (
                  <div key={`agenda-${evt.id}`} className="p-2 border border-slate-100 dark:border-slate-800 rounded-md hover:bg-slate-50 dark:hover:bg-slate-800/40 cursor-pointer" onClick={() => setSelectedEvent(evt)}>
                    <div className="flex justify-between items-center">
                      <span className="font-semibold">{evt.title}</span>
                      <Badge className="text-[9px] px-1 py-0">{evt.category}</Badge>
                    </div>
                    <p className="text-[10px] text-slate-400 mt-1 flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {evt.start_date.split("T")[1] || "All Day"}
                    </p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>

        {/* Big Calendar Grid */}
        <div className="lg:col-span-3 space-y-6">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader className="flex flex-row items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <CalendarDays className="h-5 w-5 text-indigo-500" />
                <CardTitle className="text-sm font-bold capitalize">
                  {currentDate.toLocaleString("default", { month: "long", year: "numeric" })}
                </CardTitle>
              </div>

              {/* View Toggle */}
              <div className="flex gap-1">
                {(["Month", "Week", "Day"] as ViewMode[]).map((mode) => (
                  <Button
                    key={mode}
                    size="sm"
                    variant={viewMode === mode ? "default" : "outline"}
                    onClick={() => setViewMode(mode)}
                  >
                    {mode}
                  </Button>
                ))}
              </div>
            </CardHeader>

            {/* Calendar Layout */}
            <CardContent className="p-4">
              {viewMode === "Month" && (
                <div className="grid grid-cols-7 gap-1.5 text-center text-xs">
                  {/* Days label */}
                  {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
                    <div key={d} className="font-bold text-slate-400 py-1.5">{d}</div>
                  ))}

                  {/* Grid squares (mocked 35 blocks) */}
                  {Array.from({ length: 35 }).map((_, i) => {
                    const dayNumber = (i + 1) % 31 + 1
                    const hasEvents = localEvents.filter(
                      (evt) => new Date(evt.start_date).getDate() === dayNumber
                    )

                    return (
                      <div key={i} className="min-h-[80px] border border-slate-100 dark:border-slate-800 rounded-md p-1.5 text-left relative bg-slate-50/50 dark:bg-slate-900/50">
                        <span className="font-semibold text-slate-600 dark:text-slate-400">{dayNumber}</span>
                        <div className="mt-1 space-y-1">
                          {hasEvents.map((evt) => (
                            <button
                              key={evt.id}
                              onClick={() => setSelectedEvent(evt)}
                              className={`w-full truncate text-[9px] px-1 rounded-sm font-medium ${getCategoryColor(evt.category)}`}
                            >
                              {evt.title}
                            </button>
                          ))}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}

              {viewMode !== "Month" && (
                <div className="py-8 text-center text-xs text-slate-400 italic">
                  Drag-and-drop agenda planner and {viewMode.toLowerCase()} scheduling is ready. (Awaiting live API integration)
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Create Event Drawer */}
      <CrudDrawer
        isOpen={isCreateOpen}
        onClose={() => {
          if (eventTitle && !confirm("Discard current event draft?")) return
          setIsCreateOpen(false)
          resetForm()
        }}
        title="Schedule Calendar Event"
        onSubmit={handleAddEvent}
      >
        <div className="space-y-1.5">
          <label className="block text-xs font-medium">Event Title *</label>
          <Input value={eventTitle} onChange={(e) => setEventTitle(e.target.value)} placeholder="e.g. Greenwood Annual Sports Day" autoFocus />
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium">Event Description</label>
          <Input value={eventDesc} onChange={(e) => setEventDesc(e.target.value)} placeholder="e.g. Parents attendance required" />
        </div>

        <SelectInput
          id="event-cat"
          label="Category"
          value={eventCategory}
          onChange={(e) => setEventCategory(e.target.value as EventCategory)}
          options={CATEGORIES.map((c) => ({ value: c, label: c }))}
        />

        <div className="space-y-1.5">
          <label className="block text-xs font-medium">Start Date & Time *</label>
          <Input type="datetime-local" value={eventStart} onChange={(e) => setEventStart(e.target.value)} />
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium">End Date & Time *</label>
          <Input type="datetime-local" value={eventEnd} onChange={(e) => setEventEnd(e.target.value)} />
        </div>

        {formError && <p className="text-xs text-red-600" role="alert">{formError}</p>}
      </CrudDrawer>

      {/* Event Details Overlay dialog */}
      <CrudDrawer
        isOpen={selectedEvent !== null}
        onClose={() => setSelectedEvent(null)}
        title="Calendar Event details"
        onSubmit={(e) => {
          e.preventDefault()
          if (selectedEvent) handleDeleteEvent(selectedEvent.id)
        }}
      >
        {selectedEvent && (
          <div className="space-y-4 text-xs">
            <div className="flex justify-between items-center">
              <Badge className={getCategoryColor(selectedEvent.category)}>{selectedEvent.category}</Badge>
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-800 dark:text-slate-100">{selectedEvent.title}</h3>
              {selectedEvent.description && <p className="text-slate-400 mt-1">{selectedEvent.description}</p>}
            </div>
            <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg text-slate-500 space-y-1.5">
              <p><strong>Starts:</strong> {new Date(selectedEvent.start_date).toLocaleString()}</p>
              <p><strong>Ends:</strong> {new Date(selectedEvent.end_date).toLocaleString()}</p>
            </div>
            <Button type="submit" className="w-full bg-red-600 hover:bg-red-700 text-white flex items-center justify-center gap-2">
              <Trash2 className="h-4 w-4" /> Delete Event
            </Button>
          </div>
        )}
      </CrudDrawer>

      {toast && (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      )}
    </PageContainer>
  )
}
