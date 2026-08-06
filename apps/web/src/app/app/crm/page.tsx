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
  CardContent,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent
} from "../../../components/ui"
import { 
  Users, 
  PhoneCall, 
  UserCheck, 
  PlusCircle, 
  TrendingUp,
  Filter
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface Lead {
  id: string
  parent_name: string
  student_name: string
  email: string
  phone: string
  grade_applied: string
  status: string
  created_at: string
}

export default function CRMPage() {
  const [loading, setLoading] = React.useState(true)
  const [leads, setLeads] = React.useState<Lead[]>([])
  const [searchTerm, setSearchTerm] = React.useState("")
  const [toastMessage, setToastMessage] = React.useState<string | null>(null)
  const [toastType, setToastType] = React.useState<"success" | "error">("success")

  const [drawerOpen, setDrawerOpen] = React.useState(false)
  const [formData, setFormData] = React.useState<any>({})

  const loadLeads = React.useCallback(async () => {
    setLoading(true)
    try {
      const res = await enterpriseFetch("/api/v1/crm/leads").catch(() => [])
      setLeads(Array.isArray(res) ? res : [])
    } catch (err: any) {
      setToastMessage("Failed to load CRM leads: " + err.message)
      setToastType("error")
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadLeads()
  }, [loadLeads])

  const handleCreateLead = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await enterpriseFetch("/api/v1/crm/leads", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      })

      setToastMessage("Lead created successfully")
      setToastType("success")
      setDrawerOpen(false)
      setFormData({})
      loadLeads()
    } catch (err: any) {
      setToastMessage(err.message || "Failed to create lead")
      setToastType("error")
    }
  }

  const filteredLeads = leads.filter(l => 
    l.parent_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    l.student_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    l.phone?.includes(searchTerm)
  )

  return (
    <PageContainer>
      <PageHeader 
        title="CRM & Enquiry Pipeline" 
        subtitle="Manage prospective student enquiries, track lead statuses, and convert admissions."
      >
        <Button onClick={() => setDrawerOpen(true)}>
          <PlusCircle className="mr-2 h-4 w-4" /> Add New Lead
        </Button>
      </PageHeader>

      {toastMessage && (
        <Toast 
          type={toastType} 
          message={toastMessage} 
          onClose={() => setToastMessage(null)} 
        />
      )}

      <div className="flex gap-4 mb-6">
        <div className="flex-1">
          <SearchBar 
            value={searchTerm} 
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search leads by parent name, student name, or phone..."
          />
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center p-12">
          <Spinner size="lg" />
        </div>
      ) : (
        <Card>
          <CardContent className="p-6">
            <DataTable 
              columns={[
                { header: "Parent Name", accessorKey: "parent_name" },
                { header: "Student Name", accessorKey: "student_name" },
                { header: "Contact Phone", accessorKey: "phone" },
                { header: "Grade Applied", accessorKey: "grade_applied" },
                { 
                  header: "Status", 
                  cell: (row: Lead) => (
                    <Badge variant={row.status === "CONVERTED" ? "success" : "secondary"}>
                      {row.status || "NEW"}
                    </Badge>
                  ) 
                }
              ]}
              data={filteredLeads}
            />
          </CardContent>
        </Card>
      )}

      <Drawer open={drawerOpen} onClose={() => setDrawerOpen(false)} title="Create New Admission Enquiry Lead">
        <form onSubmit={handleCreateLead} className="space-y-4 p-4">
          <div>
            <label className="block text-sm font-medium mb-1">Parent / Guardian Name</label>
            <Input 
              required
              value={formData.parent_name || ""} 
              onChange={(e) => setFormData({ ...formData, parent_name: e.target.value })} 
              placeholder="e.g. Robert Smith"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Student Name</label>
            <Input 
              required
              value={formData.student_name || ""} 
              onChange={(e) => setFormData({ ...formData, student_name: e.target.value })} 
              placeholder="e.g. John Smith"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Phone Number</label>
            <Input 
              required
              value={formData.phone || ""} 
              onChange={(e) => setFormData({ ...formData, phone: e.target.value })} 
              placeholder="e.g. +1234567890"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Email</label>
            <Input 
              type="email"
              value={formData.email || ""} 
              onChange={(e) => setFormData({ ...formData, email: e.target.value })} 
              placeholder="parent@example.com"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Grade Applied</label>
            <Input 
              required
              value={formData.grade_applied || ""} 
              onChange={(e) => setFormData({ ...formData, grade_applied: e.target.value })} 
              placeholder="e.g. Grade 10"
            />
          </div>
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="outline" type="button" onClick={() => setDrawerOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Lead</Button>
          </div>
        </form>
      </Drawer>
    </PageContainer>
  )
}
