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
  Award, 
  FileText, 
  PlusCircle,
  Calendar
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface Exam {
  id: string
  name: string
  exam_type: string
  academic_year_id: string
  start_date: string
  end_date: string
  is_published: boolean
}

export default function ExaminationPage() {
  const [loading, setLoading] = React.useState(true)
  const [exams, setExams] = React.useState<Exam[]>([])
  const [toastMessage, setToastMessage] = React.useState<string | null>(null)
  const [toastType, setToastType] = React.useState<"success" | "error">("success")

  const [drawerOpen, setDrawerOpen] = React.useState(false)
  const [formData, setFormData] = React.useState<any>({})

  const loadExams = React.useCallback(async () => {
    setLoading(true)
    try {
      const res = await enterpriseFetch("/api/v1/examination/exams").catch(() => [])
      setExams(Array.isArray(res) ? res : [])
    } catch (err: any) {
      setToastMessage("Failed to load examinations: " + err.message)
      setToastType("error")
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadExams()
  }, [loadExams])

  const handleCreateExam = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await enterpriseFetch("/api/v1/examination/exams", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      })

      setToastMessage("Examination created successfully")
      setToastType("success")
      setDrawerOpen(false)
      setFormData({})
      loadExams()
    } catch (err: any) {
      setToastMessage(err.message || "Failed to create examination")
      setToastType("error")
    }
  }

  return (
    <PageContainer>
      <PageHeader 
        title="Examination & Grading" 
        subtitle="Schedule exams, record marks, configure grading scales, and generate report cards."
      >
        <Button onClick={() => setDrawerOpen(true)}>
          <PlusCircle className="mr-2 h-4 w-4" /> Create Exam Schedule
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
                { header: "Exam Title", accessorKey: "name" },
                { header: "Type", accessorKey: "exam_type" },
                { header: "Start Date", accessorKey: "start_date" },
                { header: "End Date", accessorKey: "end_date" },
                { 
                  header: "Status", 
                  cell: (row: Exam) => (
                    <Badge variant={row.is_published ? "success" : "secondary"}>
                      {row.is_published ? "Published" : "Draft Schedule"}
                    </Badge>
                  ) 
                }
              ]}
              data={exams}
            />
          </CardContent>
        </Card>
      )}

      <Drawer open={drawerOpen} onClose={() => setDrawerOpen(false)} title="Create Examination Schedule">
        <form onSubmit={handleCreateExam} className="space-y-4 p-4">
          <div>
            <label className="block text-sm font-medium mb-1">Exam Title</label>
            <Input 
              required
              value={formData.name || ""} 
              onChange={(e) => setFormData({ ...formData, name: e.target.value })} 
              placeholder="e.g. Mid-Term Examination 2026"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Exam Type</label>
            <Input 
              required
              value={formData.exam_type || ""} 
              onChange={(e) => setFormData({ ...formData, exam_type: e.target.value })} 
              placeholder="e.g. MID_TERM / FINAL"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Start Date</label>
            <Input 
              type="date"
              required
              value={formData.start_date || ""} 
              onChange={(e) => setFormData({ ...formData, start_date: e.target.value })} 
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">End Date</label>
            <Input 
              type="date"
              required
              value={formData.end_date || ""} 
              onChange={(e) => setFormData({ ...formData, end_date: e.target.value })} 
            />
          </div>
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="outline" type="button" onClick={() => setDrawerOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Schedule</Button>
          </div>
        </form>
      </Drawer>
    </PageContainer>
  )
}
