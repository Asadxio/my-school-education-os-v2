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
  ExportMenu,
  ExportFormat,
} from "../../../components/ui"
import {
  CrudTable,
  CrudToolbar,
} from "../../../components/crud"
import { FileText, Search, Star, Printer, Download, Calendar } from "lucide-react"

interface ReportDefinition {
  id: string
  name: string
  category: "Admissions" | "Students" | "Attendance" | "Finance" | "Transport" | "Hostel" | "Library" | "LMS" | "Inventory" | "HR"
  description: string
  last_generated?: string
}

const REPORT_CATALOGUE: ReportDefinition[] = [
  { id: "rep_1", name: "Fee Overdue & Collections Summary", category: "Finance", description: "Details all outstanding student fee balances and collection run rates.", last_generated: "2026-07-24" },
  { id: "rep_2", name: "Student Attendance Monthly Ledger", category: "Attendance", description: "Detailed check-in logs and holiday exceptions for all classes.", last_generated: "2026-07-25" },
  { id: "rep_3", name: "Transport Route 4 Capacity Audit", category: "Transport", description: "Lists vehicle occupancy and route stops logs.", last_generated: "2026-07-20" },
  { id: "rep_4", name: "Hostel Occupancy & Bed Allocation Audit", category: "Hostel", description: "Summary of empty rooms and active dinings.", last_generated: "2026-07-15" },
  { id: "rep_5", name: "LMS Curriculum Progress Report", category: "LMS", description: "Syllabus reading status across Grade 10-12.", last_generated: "2026-07-23" },
  { id: "rep_6", name: "Staff Payroll Ledger Summary", category: "HR", description: "Consolidated list of employee salaries and allowances.", last_generated: "2026-07-10" },
]

export default function ReportsCenter() {
  const [selectedCategory, setSelectedCategory] = React.useState<string>("ALL")
  const [searchQuery, setSearchQuery] = React.useState("")
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" } | null>(null)
  
  const [reportLogs, setReportLogs] = React.useState<any[]>([
    { id: "log_1", date: "2026-07-25 10:30", type: "Fee Summary Report", formats: "PDF", size: "1.2 MB", status: "Success" },
    { id: "log_2", date: "2026-07-25 11:15", type: "LMS Engagement Grid", formats: "Excel", size: "640 KB", status: "Success" },
  ])

  const showToast = (message: string, type: "success" | "error" = "success") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  const handleExport = (format: ExportFormat) => {
    showToast(`Generating report export package in ${format.toUpperCase()} format...`, "success")
    
    // Simulate report log entry
    setTimeout(() => {
      const newLog = {
        id: "log_" + Math.random().toString(36).substring(2, 9),
        date: new Date().toISOString().replace("T", " ").substring(0, 16),
        type: "Custom Filter Report",
        formats: format.toUpperCase(),
        size: "340 KB",
        status: "Success"
      }
      setReportLogs((prev) => [newLog, ...prev])
      showToast(`Export success! File downloaded.`, "success")
    }, 1500)
  }

  const handlePrint = () => {
    showToast("Opening print dialog interface...", "success")
    if (typeof window !== "undefined") {
      window.print()
    }
  }

  const filteredReports = REPORT_CATALOGUE.filter((rep) => {
    const matchesCategory = selectedCategory === "ALL" || rep.category === selectedCategory
    const matchesSearch = rep.name.toLowerCase().includes(searchQuery.toLowerCase()) || rep.description.toLowerCase().includes(searchQuery.toLowerCase())
    return matchesCategory && matchesSearch
  })

  const columns = [
    {
      header: "Category",
      accessor: (r: ReportDefinition) => <Badge>{r.category}</Badge>,
    },
    {
      header: "Report Name",
      accessor: (r: ReportDefinition) => (
        <div>
          <div className="font-semibold text-slate-800 dark:text-slate-200">{r.name}</div>
          <div className="text-[10px] text-slate-400 mt-0.5">{r.description}</div>
        </div>
      ),
    },
    {
      header: "Last Run Date",
      accessor: (r: ReportDefinition) => (
        <span className="text-slate-500 font-medium">
          {r.last_generated ? r.last_generated : "Never"}
        </span>
      ),
    },
    {
      header: "Actions",
      accessor: (r: ReportDefinition) => (
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => handleExport("pdf")}>
            <Download className="h-3.5 w-3.5 mr-1" /> PDF
          </Button>
          <Button size="sm" variant="outline" onClick={() => handleExport("excel")}>
            <Download className="h-3.5 w-3.5 mr-1" /> Excel
          </Button>
        </div>
      ),
    },
  ]

  const logColumns = [
    {
      header: "Generated Date",
      accessor: (l: any) => <span>{l.date}</span>,
    },
    {
      header: "Report Title",
      accessor: (l: any) => <span className="font-semibold">{l.type}</span>,
    },
    {
      header: "Format",
      accessor: (l: any) => <Badge>{l.formats}</Badge>,
    },
    {
      header: "File Size",
      accessor: (l: any) => <span className="text-slate-400 font-medium">{l.size}</span>,
    },
    {
      header: "Status",
      accessor: (l: any) => <Badge variant="success">{l.status}</Badge>,
    },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Enterprise Reports Engine"
        description="Filter records, compile metrics tables, build custom visual segments, and export print documents."
        actions={
          <div className="flex gap-2">
            <Button size="sm" variant="outline" onClick={handlePrint}>
              <Printer className="mr-2 h-4 w-4" /> Print View
            </Button>
            <ExportMenu onExport={handleExport} />
          </div>
        }
      />

      <div className="grid gap-6 md:grid-cols-4">
        {/* Categories panel */}
        <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 h-fit">
          <CardHeader>
            <CardTitle className="text-sm font-bold flex items-center gap-2">
              <FileText className="h-4 w-4 text-indigo-500" />
              Report Categories
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-1">
            {[
              "ALL",
              "Admissions",
              "Students",
              "Attendance",
              "Finance",
              "Transport",
              "Hostel",
              "Library",
              "LMS",
              "HR",
            ].map((cat) => (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                className={`w-full text-left text-xs p-2 rounded-lg transition-colors font-medium ${
                  selectedCategory === cat
                    ? "bg-indigo-50 dark:bg-indigo-950/20 text-indigo-600 dark:text-indigo-400"
                    : "text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/40"
                }`}
              >
                {cat === "ALL" ? "All Modules" : cat}
              </button>
            ))}
          </CardContent>
        </Card>

        {/* Reports tables and list */}
        <div className="md:col-span-3 space-y-6">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-bold">Standard ERP Templates</CardTitle>
            </CardHeader>
            <CardContent className="pt-2">
              <CrudToolbar
                onSearch={setSearchQuery}
                searchPlaceholder="Search template names..."
                canCreate={false}
              />
              <CrudTable
                columns={columns}
                data={filteredReports}
                isLoading={false}
                entityName="report templates"
              />
            </CardContent>
          </Card>

          {/* Historical Logs */}
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <Calendar className="h-4 w-4 text-indigo-500" />
                Recently Generated Report Logs
              </CardTitle>
            </CardHeader>
            <CardContent>
              <CrudTable
                columns={logColumns}
                data={reportLogs}
                isLoading={false}
                entityName="historical reports logs"
              />
            </CardContent>
          </Card>
        </div>
      </div>

      {toast && (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      )}
    </PageContainer>
  )
}
