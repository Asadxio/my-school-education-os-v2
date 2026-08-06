"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  DataTable,
  Button,
  Badge,
  Drawer,
  Input,
  Spinner,
  Toast,
  Card,
  CardContent
} from "../../../components/ui"
import { 
  Clock, 
  Calendar, 
  UserCheck, 
  PlusCircle
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface Slot {
  id: string
  class_id: string
  section_id: string
  subject_id: string
  teacher_id: string
  day_of_week: number
  period_number: number
}

export default function TimetablePage() {
  const [loading, setLoading] = React.useState(true)
  const [slots, setSlots] = React.useState<Slot[]>([])
  const [toastMessage, setToastMessage] = React.useState<string | null>(null)
  const [toastType, setToastType] = React.useState<"success" | "error">("success")

  const [drawerOpen, setDrawerOpen] = React.useState(false)
  const [formData, setFormData] = React.useState<any>({})

  const loadSlots = React.useCallback(async () => {
    setLoading(true)
    try {
      const res = await enterpriseFetch("/api/v1/timetable/slots").catch(() => [])
      setSlots(Array.isArray(res) ? res : [])
    } catch (err: any) {
      setToastMessage("Failed to load timetable slots: " + err.message)
      setToastType("error")
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadSlots()
  }, [loadSlots])

  const handleCreateSlot = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await enterpriseFetch("/api/v1/timetable/slots", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      })

      setToastMessage("Timetable slot created successfully")
      setToastType("success")
      setDrawerOpen(false)
      setFormData({})
      loadSlots()
    } catch (err: any) {
      setToastMessage(err.message || "Failed to create timetable slot")
      setToastType("error")
    }
  }

  const daysMap: Record<number, string> = {
    1: "Monday",
    2: "Tuesday",
    3: "Wednesday",
    4: "Thursday",
    5: "Friday",
    6: "Saturday",
    7: "Sunday"
  }

  return (
    <PageContainer>
      <PageHeader 
        title="Timetable & Slot Matrix" 
        subtitle="Configure master class timetables, assign period slots, and resolve teacher availability conflicts."
      >
        <Button onClick={() => setDrawerOpen(true)}>
          <PlusCircle className="mr-2 h-4 w-4" /> Add Period Slot
        </Button>
      </PageHeader>

      {toastMessage && (
        <Toast 
          type={toastType} 
          message={toastMessage} 
          onClose={() => setToastMessage(null)} 
        />
      )}

      {loading ? (
        <div className="flex justify-center p-12">
          <Spinner size="lg" />
        </div>
      ) : (
        <Card>
          <CardContent className="p-6">
            <DataTable 
              columns={[
                { 
                  header: "Day of Week", 
                  cell: (row: Slot) => daysMap[row.day_of_week] || `Day ${row.day_of_week}` 
                },
                { header: "Period #", accessorKey: "period_number" },
                { header: "Class ID", accessorKey: "class_id" },
                { header: "Section ID", accessorKey: "section_id" },
                { header: "Teacher ID", accessorKey: "teacher_id" }
              ]}
              data={slots}
            />
          </CardContent>
        </Card>
      )}

      <Drawer open={drawerOpen} onClose={() => setDrawerOpen(false)} title="Add Timetable Slot">
        <form onSubmit={handleCreateSlot} className="space-y-4 p-4">
          <div>
            <label className="block text-sm font-medium mb-1">Day of Week (1=Mon, 5=Fri)</label>
            <Input 
              type="number"
              min={1}
              max={7}
              required
              value={formData.day_of_week || 1} 
              onChange={(e) => setFormData({ ...formData, day_of_week: parseInt(e.target.value) })} 
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Period Number</label>
            <Input 
              type="number"
              min={1}
              max={12}
              required
              value={formData.period_number || 1} 
              onChange={(e) => setFormData({ ...formData, period_number: parseInt(e.target.value) })} 
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Class ID</label>
            <Input 
              required
              value={formData.class_id || ""} 
              onChange={(e) => setFormData({ ...formData, class_id: e.target.value })} 
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Teacher ID</label>
            <Input 
              required
              value={formData.teacher_id || ""} 
              onChange={(e) => setFormData({ ...formData, teacher_id: e.target.value })} 
            />
          </div>
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="outline" type="button" onClick={() => setDrawerOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Slot</Button>
          </div>
        </form>
      </Drawer>
    </PageContainer>
  )
}
