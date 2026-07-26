"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  FilterPanel,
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
  PlusCircle, 
  X, 
  FileText, 
  CheckCircle2, 
  FileUp, 
  ChevronRight
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface AdmissionDocument {
  id: string
  document_type: string
  storage_key: string
  mime_type: string
  size: number
  status: string
}

interface Applicant {
  id: string
  first_name: string
  last_name: string
  email: string
  phone: string
  target_grade: string
  status: string
  created_at: string
  documents?: AdmissionDocument[]
}

interface SearchResponse {
  items: Applicant[]
  total: number
  skip: number
  limit: number
  has_more: boolean
}

export default function AdmissionsPage() {
  const [data, setData] = React.useState<Applicant[]>([])
  const [totalCount, setTotalCount] = React.useState(0)
  const [searchQuery, setSearchQuery] = React.useState("")
  const [statusFilter, setStatusFilter] = React.useState("")
  const [currentPage, setCurrentPage] = React.useState(1)
  const [isLoading, setIsLoading] = React.useState(false)
  
  // Dialog / Drawer states
  const [isCreateOpen, setIsCreateOpen] = React.useState(false)
  const [isDetailOpen, setIsDetailOpen] = React.useState(false)
  const [selectedApplicant, setSelectedApplicant] = React.useState<Applicant | null>(null)
  
  // Form states
  const [formFirstName, setFormFirstName] = React.useState("")
  const [formLastName, setFormLastName] = React.useState("")
  const [formEmail, setFormEmail] = React.useState("")
  const [formPhone, setFormPhone] = React.useState("")
  const [formTargetGrade, setFormTargetGrade] = React.useState("Grade 1")
  const [isSubmitting, setIsSubmitting] = React.useState(false)
  
  // Workflow inputs
  const [admNumber, setAdmNumber] = React.useState("")
  const [notes, setNotes] = React.useState("")
  
  // Toast
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" | "info" | "warning" } | null>(null)

  const pageSize = 10

  const showToast = (message: string, type: "success" | "error" | "info" | "warning" = "info") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const fetchApplicants = React.useCallback(async () => {
    setIsLoading(true)
    const skip = (currentPage - 1) * pageSize
    let url = `/api/v1/admissions/applicants/search?skip=${skip}&limit=${pageSize}`
    if (searchQuery) url += `&q=${encodeURIComponent(searchQuery)}`
    if (statusFilter) url += `&status=${encodeURIComponent(statusFilter)}`

    const res = await enterpriseFetch<SearchResponse>(url)
    if (res.success && res.data) {
      setData(res.data.items)
      setTotalCount(res.data.total)
    } else {
      showToast(res.message || "Failed to fetch applicants", "error")
    }
    setIsLoading(false)
  }, [currentPage, searchQuery, statusFilter])

  React.useEffect(() => {
    fetchApplicants()
  }, [fetchApplicants])

  const handleFilterChange = (name: string, value: string) => {
    if (name === "status") {
      setStatusFilter(value)
      setCurrentPage(1)
    }
  }

  const handleCreateApplicant = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!formFirstName || !formLastName || !formEmail || !formPhone || !formTargetGrade) {
      showToast("Please fill in all required fields", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch<Applicant>("/api/v1/admissions/applicants", {
      method: "POST",
      body: JSON.stringify({
        first_name: formFirstName,
        last_name: formLastName,
        email: formEmail,
        phone: formPhone,
        target_grade: formTargetGrade
      })
    })

    if (res.success && res.data) {
      showToast("Applicant registered successfully", "success")
      setIsCreateOpen(false)
      // Reset form fields
      setFormFirstName("")
      setFormLastName("")
      setFormEmail("")
      setFormPhone("")
      setFormTargetGrade("Grade 1")
      fetchApplicants()
    } else {
      showToast(res.message || "Failed to register applicant", "error")
    }
    setIsSubmitting(false)
  }

  const handleTriggerAction = async (action: "submit" | "verify" | "approve" | "reject" | "waitlist") => {
    if (!selectedApplicant) return
    setIsSubmitting(true)

    let bodyObj: any = {}
    if (action === "verify") {
      bodyObj = { verified_by: "admin", notes }
    } else if (action === "approve") {
      if (!admNumber) {
        showToast("Please assign a valid Admission Number", "warning")
        setIsSubmitting(false)
        return
      }
      bodyObj = { approved_by: "admin", notes, admission_number: admNumber }
    } else if (action === "reject") {
      bodyObj = { rejected_by: "admin", notes }
    } else if (action === "waitlist") {
      bodyObj = { notes }
    }

    const res = await enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${selectedApplicant.id}/${action}`, {
      method: "POST",
      body: JSON.stringify(bodyObj)
    })

    if (res.success && res.data) {
      showToast(`Applicant status successfully updated to ${res.data.status}`, "success")
      setSelectedApplicant(res.data)
      setNotes("")
      setAdmNumber("")
      fetchApplicants()
    } else {
      showToast(res.message || `Failed to perform ${action}`, "error")
    }
    setIsSubmitting(false)
  }

  const handleUploadDocument = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!selectedApplicant || !e.target.files || e.target.files.length === 0) return
    const file = e.target.files[0]
    setIsSubmitting(true)
    
    // Link document details in database
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch(`http://localhost:8000/api/v1/admissions/applicantdocuments`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": token ? `Bearer ${token}` : "",
          "x-tenant-id": "default"
        },
        body: JSON.stringify({
          applicant_id: selectedApplicant.id,
          document_type: "IDENTIFICATION",
          storage_key: `documents/${selectedApplicant.id}/${file.name}`,
          mime_type: file.type || "application/octet-stream",
          size: file.size
        })
      })
      if (res.ok) {
        showToast("Document metadata linked successfully", "success")
        // Refresh details
        const detailsRes = await enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${selectedApplicant.id}`)
        if (detailsRes.success && detailsRes.data) {
          setSelectedApplicant(detailsRes.data)
        }
      } else {
        showToast("Failed to link document", "error")
      }
    } catch (err) {
      showToast("Upload operation failed", "error")
    }
    setIsSubmitting(false)
  }

  const columns = [
    {
      header: "Name",
      accessor: (item: Applicant) => (
        <div className="flex flex-col">
          <span className="font-semibold text-slate-900 dark:text-slate-100">{item.first_name} {item.last_name}</span>
          <span className="text-xs text-slate-500 dark:text-slate-400">{item.email}</span>
        </div>
      )
    },
    { header: "Phone", accessor: (item: Applicant) => <span>{item.phone}</span> },
    { header: "Grade", accessor: (item: Applicant) => <Badge className="bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200">{item.target_grade}</Badge> },
    {
      header: "Status",
      accessor: (item: Applicant) => {
        const variants: Record<string, "success" | "warning" | "destructive" | "default" | "secondary"> = {
          APPROVED: "success",
          SUBMITTED: "default",
          UNDER_REVIEW: "warning",
          WAITLISTED: "secondary",
          REJECTED: "destructive",
          DRAFT: "secondary",
        }
        return <Badge variant={variants[item.status] || "secondary"}>{item.status}</Badge>
      },
    },
    { 
      header: "Created", 
      accessor: (item: Applicant) => (
        <span className="text-xs text-slate-500 dark:text-slate-400">
          {item.created_at ? new Date(item.created_at).toLocaleDateString() : "-"}
        </span>
      ) 
    },
    {
      header: "Actions",
      accessor: (item: Applicant) => (
        <Button 
          size="sm" 
          variant="outline" 
          onClick={() => {
            setSelectedApplicant(item)
            setIsDetailOpen(true)
          }}
        >
          Manage
          <ChevronRight className="ml-1 h-3.5 w-3.5" />
        </Button>
      ),
    },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Admissions & Applicants"
        description="Review, verify, and approve incoming student applications"
        actions={
          <Button size="sm" onClick={() => setIsCreateOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs">
            <PlusCircle className="mr-2 h-4 w-4" />
            New Applicant
          </Button>
        }
      />

      {/* Query Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <SearchBar onSearch={(q) => { setSearchQuery(q); setCurrentPage(1); }} placeholder="Search by name, email or phone..." />
        <FilterPanel
          fields={[
            {
              name: "status",
              label: "Workflow Status",
              options: [
                { label: "Draft", value: "DRAFT" },
                { label: "Submitted", value: "SUBMITTED" },
                { label: "Under Review", value: "UNDER_REVIEW" },
                { label: "Approved", value: "APPROVED" },
                { label: "Rejected", value: "REJECTED" },
                { label: "Waitlisted", value: "WAITLISTED" },
              ],
            },
          ]}
          selectedFilters={{ status: statusFilter }}
          onFilterChange={handleFilterChange}
        />
      </div>

      {/* Main Grid */}
      <DataTable
        columns={columns}
        data={data}
        pageSize={pageSize}
        currentPage={currentPage}
        onPageChange={setCurrentPage}
        totalCount={totalCount}
        isLoading={isLoading}
      />

      {/* Create Applicant Drawer */}
      <Drawer isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Register New Applicant</h3>
            <button onClick={() => setIsCreateOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleCreateApplicant} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">First Name</label>
              <Input value={formFirstName} onChange={(e) => setFormFirstName(e.target.value)} placeholder="e.g. David" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Last Name</label>
              <Input value={formLastName} onChange={(e) => setFormLastName(e.target.value)} placeholder="e.g. Miller" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Email Address</label>
              <Input type="email" value={formEmail} onChange={(e) => setFormEmail(e.target.value)} placeholder="e.g. david.miller@example.com" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Phone Number</label>
              <Input value={formPhone} onChange={(e) => setFormPhone(e.target.value)} placeholder="e.g. +1 555-0199" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Target Grade</label>
              <select 
                value={formTargetGrade} 
                onChange={(e) => setFormTargetGrade(e.target.value)}
                className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-hidden dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
              >
                {["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Grade 5", "Grade 6", "Grade 7", "Grade 8", "Grade 9", "Grade 10", "Grade 11", "Grade 12"].map(grade => (
                  <option key={grade} value={grade}>{grade}</option>
                ))}
              </select>
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Save Applicant"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsCreateOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Details & Actions Drawer */}
      <Drawer isOpen={isDetailOpen} onClose={() => setIsDetailOpen(false)} side="right" className="w-[450px] flex flex-col h-full justify-between overflow-y-auto">
        {selectedApplicant && (
          <div className="space-y-6">
            <div className="flex items-center justify-between border-b pb-4 dark:border-slate-800">
              <div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
                  {selectedApplicant.first_name} {selectedApplicant.last_name}
                </h3>
                <span className="text-xs text-slate-500">ID: {selectedApplicant.id}</span>
              </div>
              <button onClick={() => setIsDetailOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Profile Overview Card */}
            <Card className="bg-slate-50 dark:bg-slate-950 border-0">
              <CardContent className="p-4 space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-500 font-medium">Email</span>
                  <span className="text-slate-800 dark:text-slate-200">{selectedApplicant.email}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500 font-medium">Phone</span>
                  <span className="text-slate-800 dark:text-slate-200">{selectedApplicant.phone}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500 font-medium">Target Grade</span>
                  <span className="text-slate-800 dark:text-slate-200 font-semibold">{selectedApplicant.target_grade}</span>
                </div>
                <div className="flex justify-between items-center pt-1 border-t border-slate-200 dark:border-slate-800 mt-2">
                  <span className="text-slate-500 font-medium">Workflow Status</span>
                  <Badge className="px-2 py-0.5">{selectedApplicant.status}</Badge>
                </div>
              </CardContent>
            </Card>

            {/* Workflow Control Box */}
            <div className="space-y-3">
              <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Workflow Transitions</h4>
              
              {selectedApplicant.status === "DRAFT" && (
                <Button onClick={() => handleTriggerAction("submit")} className="w-full bg-blue-600 hover:bg-blue-700 text-white" disabled={isSubmitting}>
                  {isSubmitting ? <Spinner size="sm" /> : "Submit Application"}
                </Button>
              )}

              {selectedApplicant.status === "SUBMITTED" && (
                <div className="space-y-2">
                  <label className="text-xs font-semibold text-slate-500">Verification Notes</label>
                  <Input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. All documents reviewed and verified" />
                  <Button onClick={() => handleTriggerAction("verify")} className="w-full bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                    {isSubmitting ? <Spinner size="sm" /> : "Verify Documents"}
                  </Button>
                </div>
              )}

              {selectedApplicant.status === "UNDER_REVIEW" && (
                <div className="space-y-4 p-4 border border-slate-200 dark:border-slate-800 rounded-lg">
                  <div>
                    <label className="text-xs font-semibold text-slate-500 mb-1 block">Decision Notes</label>
                    <Input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Decision notes..." />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-500 mb-1 block">Assign Admission Number</label>
                    <Input value={admNumber} onChange={(e) => setAdmNumber(e.target.value)} placeholder="e.g. ADM-2026-0041" />
                  </div>
                  <div className="flex gap-2">
                    <Button onClick={() => handleTriggerAction("approve")} className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white" disabled={isSubmitting}>
                      {isSubmitting ? <Spinner size="sm" /> : "Approve & Admit"}
                    </Button>
                    <Button onClick={() => handleTriggerAction("reject")} variant="outline" className="flex-1 border-red-200 text-red-600 hover:bg-red-50" disabled={isSubmitting}>
                      Reject
                    </Button>
                  </div>
                  <Button onClick={() => handleTriggerAction("waitlist")} variant="outline" className="w-full border-slate-200" disabled={isSubmitting}>
                    Waitlist Applicant
                  </Button>
                </div>
              )}

              {selectedApplicant.status === "APPROVED" && (
                <div className="flex items-center gap-2 p-3 bg-emerald-50 dark:bg-emerald-950/20 text-emerald-800 dark:text-emerald-300 rounded-lg text-sm">
                  <CheckCircle2 className="h-5 w-5 flex-shrink-0" />
                  <span>Applicant has been approved and successfully enrolled as a student!</span>
                </div>
              )}
            </div>

            {/* Documents Section */}
            <div className="space-y-3">
              <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Applicant Documents</h4>
              
              <div className="border border-dashed border-slate-200 dark:border-slate-800 rounded-lg p-4 flex flex-col items-center justify-center bg-slate-50 dark:bg-slate-950/30">
                <FileUp className="h-8 w-8 text-slate-400 mb-2" />
                <label className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 cursor-pointer hover:underline">
                  Upload file...
                  <input type="file" onChange={handleUploadDocument} className="hidden" />
                </label>
                <span className="text-[10px] text-slate-400 mt-1">PDF, JPG or PNG up to 10MB</span>
              </div>

              <div className="space-y-2 mt-2">
                {selectedApplicant.documents && selectedApplicant.documents.length > 0 ? (
                  selectedApplicant.documents.map((doc) => (
                    <div key={doc.id} className="flex items-center justify-between p-3 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-lg text-sm">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-indigo-500" />
                        <div className="flex flex-col">
                          <span className="font-semibold text-slate-800 dark:text-slate-200">{doc.document_type}</span>
                          <span className="text-[10px] text-slate-400">Size: {(doc.size / 1024).toFixed(1)} KB</span>
                        </div>
                      </div>
                      <Badge variant={doc.status === "VERIFIED" ? "success" : "warning"}>{doc.status}</Badge>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-400 text-center py-2">No documents linked yet</p>
                )}
              </div>
            </div>
          </div>
        )}
      </Drawer>

      {/* Toast Alert */}
      {toast && (
        <div className="fixed bottom-4 right-4 z-50">
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        </div>
      )}
    </PageContainer>
  )
}
