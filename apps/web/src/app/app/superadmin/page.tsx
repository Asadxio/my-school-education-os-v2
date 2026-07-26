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
  PlusCircle, 
  X, 
  Trash2, 
  Calendar, 
  Building, 
  Layers, 
  ListFilter,
  Shield,
  Activity
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface AcademicYear {
  id: string
  start_date: string
  end_date: string
  is_active: boolean
}

interface Campus {
  id: string
  name: string
  code: string
}

interface AcademicClass {
  id: string
  name: string
  capacity: number
  campus_id: string
}

interface AcademicSection {
  id: string
  name: string
  class_id: string
}

interface SystemLog {
  id: string
  action: string
  actor: string
  ipAddress: string
  timestamp: string
  severity: string
}

const MOCK_LOGS: SystemLog[] = [
  { id: "LOG-101", action: "Updated School Theme Config", actor: "Super Admin", ipAddress: "192.168.1.50", timestamp: "2026-07-18 10:24:15", severity: "Low" },
  { id: "LOG-102", action: "Tenant Migration Initiated", actor: "System Agent", ipAddress: "localhost", timestamp: "2026-07-18 09:12:00", severity: "High" },
  { id: "LOG-103", action: "Failed Login Attempt (User principal)", actor: "Unknown IP", ipAddress: "172.56.24.12", timestamp: "2026-07-18 08:44:10", severity: "Medium" },
  { id: "LOG-104", action: "Admitted Student John Doe", actor: "Principal", ipAddress: "192.168.1.52", timestamp: "2026-07-18 08:30:00", severity: "Low" },
]

export default function SuperadminSettingsPage() {
  const [activeTab, setActiveTab] = React.useState("years")
  
  // Data States
  const [years, setYears] = React.useState<AcademicYear[]>([])
  const [campuses, setCampuses] = React.useState<Campus[]>([])
  const [classes, setClasses] = React.useState<AcademicClass[]>([])
  const [sections, setSections] = React.useState<AcademicSection[]>([])
  const [logs, setLogs] = React.useState<SystemLog[]>(MOCK_LOGS)
  
  const [isLoading, setIsLoading] = React.useState(false)
  const [isSubmitting, setIsSubmitting] = React.useState(false)
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" | "info" | "warning" } | null>(null)

  // Drawers
  const [isYearOpen, setIsYearOpen] = React.useState(false)
  const [isCampusOpen, setIsCampusOpen] = React.useState(false)
  const [isClassOpen, setIsClassOpen] = React.useState(false)
  const [isSectionOpen, setIsSectionOpen] = React.useState(false)

  // Forms
  const [yearStart, setYearStart] = React.useState("")
  const [yearEnd, setYearEnd] = React.useState("")
  const [yearActive, setYearActive] = React.useState(true)

  const [campusName, setCampusName] = React.useState("")
  const [campusCode, setCampusCode] = React.useState("")

  const [classNameInput, setClassNameInput] = React.useState("")
  const [classCapacity, setClassCapacity] = React.useState("30")
  const [classCampusId, setClassCampusId] = React.useState("")

  const [secName, setSecName] = React.useState("")
  const [secClassId, setSecClassId] = React.useState("")

  const [searchQuery, setSearchQuery] = React.useState("")

  const showToast = (message: string, type: "success" | "error" | "info" | "warning" = "info") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  // Academic Years
  const fetchYears = React.useCallback(async () => {
    setIsLoading(true)
    const res = await enterpriseFetch<AcademicYear[]>("/api/v1/academics/academicyears")
    if (res.success && res.data) {
      setYears(res.data)
    } else {
      showToast(res.message || "Failed to load academic years", "error")
    }
    setIsLoading(false)
  }, [])

  const handleAddYear = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!yearStart || !yearEnd) {
      showToast("Please fill in start and end dates", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch<AcademicYear>("/api/v1/academics/academicyears", {
      method: "POST",
      body: JSON.stringify({
        start_date: yearStart,
        end_date: yearEnd,
        is_active: yearActive
      })
    })
    if (res.success && res.data) {
      showToast("Academic Year configured successfully", "success")
      setIsYearOpen(false)
      setYearStart("")
      setYearEnd("")
      fetchYears()
    } else {
      showToast(res.message || "Failed to save academic year", "error")
    }
    setIsSubmitting(false)
  }

  const handleDeleteYear = async (id: string) => {
    if (!confirm("Are you sure you want to delete this Academic Year?")) return
    setIsLoading(true)
    const res = await enterpriseFetch(`/api/v1/academics/academicyears/${id}`, {
      method: "DELETE"
    })
    if (res.success) {
      showToast("Academic Year deleted successfully", "success")
      fetchYears()
    } else {
      showToast(res.message || "Failed to delete Academic Year", "error")
    }
    setIsLoading(false)
  }

  // Campuses
  const fetchCampuses = React.useCallback(async () => {
    setIsLoading(true)
    const res = await enterpriseFetch<Campus[]>("/api/v1/academics/campuses")
    if (res.success && res.data) {
      setCampuses(res.data)
      if (res.data.length > 0) {
        setClassCampusId(res.data[0].id)
      }
    } else {
      showToast(res.message || "Failed to load campuses", "error")
    }
    setIsLoading(false)
  }, [])

  const handleAddCampus = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!campusName || !campusCode) {
      showToast("Please fill in campus details", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch<Campus>("/api/v1/academics/campuses", {
      method: "POST",
      body: JSON.stringify({
        name: campusName,
        code: campusCode
      })
    })
    if (res.success && res.data) {
      showToast("Campus created successfully", "success")
      setIsCampusOpen(false)
      setCampusName("")
      setCampusCode("")
      fetchCampuses()
    } else {
      showToast(res.message || "Failed to create campus", "error")
    }
    setIsSubmitting(false)
  }

  const handleDeleteCampus = async (id: string) => {
    if (!confirm("Are you sure you want to delete this campus?")) return
    setIsLoading(true)
    const res = await enterpriseFetch(`/api/v1/academics/campuses/${id}`, {
      method: "DELETE"
    })
    if (res.success) {
      showToast("Campus deleted successfully", "success")
      fetchCampuses()
    } else {
      showToast(res.message || "Failed to delete campus", "error")
    }
    setIsLoading(false)
  }

  // Classes
  const fetchClasses = React.useCallback(async () => {
    setIsLoading(true)
    const res = await enterpriseFetch<AcademicClass[]>("/api/v1/academics/academicclasses")
    if (res.success && res.data) {
      setClasses(res.data)
      if (res.data.length > 0) {
        setSecClassId(res.data[0].id)
      }
    } else {
      showToast(res.message || "Failed to load academic classes", "error")
    }
    setIsLoading(false)
  }, [])

  const handleAddClass = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!classNameInput || !classCampusId) {
      showToast("Please provide Class Name and select a Campus", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch<AcademicClass>("/api/v1/academics/academicclasses", {
      method: "POST",
      body: JSON.stringify({
        name: classNameInput,
        capacity: parseInt(classCapacity) || 30,
        campus_id: classCampusId
      })
    })
    if (res.success && res.data) {
      showToast("Academic Class created successfully", "success")
      setIsClassOpen(false)
      setClassNameInput("")
      fetchClasses()
    } else {
      showToast(res.message || "Failed to create class", "error")
    }
    setIsSubmitting(false)
  }

  const handleDeleteClass = async (id: string) => {
    if (!confirm("Are you sure you want to delete this class?")) return
    setIsLoading(true)
    const res = await enterpriseFetch(`/api/v1/academics/academicclasses/${id}`, {
      method: "DELETE"
    })
    if (res.success) {
      showToast("Class deleted successfully", "success")
      fetchClasses()
    } else {
      showToast(res.message || "Failed to delete class", "error")
    }
    setIsLoading(false)
  }

  // Sections
  const fetchSections = React.useCallback(async () => {
    setIsLoading(true)
    const res = await enterpriseFetch<AcademicSection[]>("/api/v1/academics/academicsections")
    if (res.success && res.data) {
      setSections(res.data)
    } else {
      showToast(res.message || "Failed to load academic sections", "error")
    }
    setIsLoading(false)
  }, [])

  const handleAddSection = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!secName || !secClassId) {
      showToast("Section Name and Class mapping are required", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch<AcademicSection>("/api/v1/academics/academicsections", {
      method: "POST",
      body: JSON.stringify({
        name: secName,
        class_id: secClassId
      })
    })
    if (res.success && res.data) {
      showToast("Academic Section created successfully", "success")
      setIsSectionOpen(false)
      setSecName("")
      fetchSections()
    } else {
      showToast(res.message || "Failed to create section", "error")
    }
    setIsSubmitting(false)
  }

  const handleDeleteSection = async (id: string) => {
    if (!confirm("Are you sure you want to delete this section?")) return
    setIsLoading(true)
    const res = await enterpriseFetch(`/api/v1/academics/academicsections/${id}`, {
      method: "DELETE"
    })
    if (res.success) {
      showToast("Section deleted successfully", "success")
      fetchSections()
    } else {
      showToast(res.message || "Failed to delete section", "error")
    }
    setIsLoading(false)
  }

  React.useEffect(() => {
    if (activeTab === "years") fetchYears()
    else if (activeTab === "campuses") fetchCampuses()
    else if (activeTab === "classes") {
      fetchCampuses()
      fetchClasses()
    } else if (activeTab === "sections") {
      fetchClasses()
      fetchSections()
    }
  }, [activeTab, fetchYears, fetchCampuses, fetchClasses, fetchSections])

  // Year Columns
  const yearColumns = [
    { header: "Start Date", accessor: (item: AcademicYear) => <span className="font-semibold text-slate-800 dark:text-slate-100">{item.start_date}</span> },
    { header: "End Date", accessor: (item: AcademicYear) => <span>{item.end_date}</span> },
    { 
      header: "Status", 
      accessor: (item: AcademicYear) => (
        <Badge variant={item.is_active ? "success" : "secondary"}>
          {item.is_active ? "Active Term" : "Archived"}
        </Badge>
      ) 
    },
    {
      header: "Actions",
      accessor: (item: AcademicYear) => (
        <Button size="sm" variant="secondary" className="text-red-500 hover:text-red-650" onClick={() => handleDeleteYear(item.id)}>
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      )
    }
  ]

  // Campus Columns
  const campusColumns = [
    { header: "Campus Name", accessor: (item: Campus) => <span className="font-semibold text-slate-800 dark:text-slate-100">{item.name}</span> },
    { header: "Code", accessor: (item: Campus) => <Badge className="bg-slate-100 text-slate-800 font-mono">{item.code}</Badge> },
    {
      header: "Actions",
      accessor: (item: Campus) => (
        <Button size="sm" variant="secondary" className="text-red-500 hover:text-red-650" onClick={() => handleDeleteCampus(item.id)}>
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      )
    }
  ]

  // Class Columns
  const classColumns = [
    { header: "Class / Grade Name", accessor: (item: AcademicClass) => <span className="font-semibold text-slate-850 dark:text-slate-150">{item.name}</span> },
    { header: "Max Capacity", accessor: (item: AcademicClass) => <span>{item.capacity} students</span> },
    { header: "Campus ID Reference", accessor: (item: AcademicClass) => <span className="text-xs text-slate-500 font-mono">{item.campus_id}</span> },
    {
      header: "Actions",
      accessor: (item: AcademicClass) => (
        <Button size="sm" variant="secondary" className="text-red-500 hover:text-red-650" onClick={() => handleDeleteClass(item.id)}>
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      )
    }
  ]

  // Section Columns
  const sectionColumns = [
    { header: "Section Identifier", accessor: (item: AcademicSection) => <span className="font-semibold text-slate-900 dark:text-slate-100">{item.name}</span> },
    { header: "Associated Class ID", accessor: (item: AcademicSection) => <span className="text-xs text-slate-500 font-mono">{item.class_id}</span> },
    {
      header: "Actions",
      accessor: (item: AcademicSection) => (
        <Button size="sm" variant="secondary" className="text-red-500 hover:text-red-650" onClick={() => handleDeleteSection(item.id)}>
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      )
    }
  ]

  // Log Columns
  const filteredLogs = logs.filter(item => 
    item.action.toLowerCase().includes(searchQuery.toLowerCase()) || 
    item.actor.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const logColumns = [
    { header: "Log ID", accessor: (item: SystemLog) => <span className="font-semibold">{item.id}</span> },
    { header: "Action Executed", accessor: (item: SystemLog) => <span>{item.action}</span> },
    { header: "Actor Identity", accessor: (item: SystemLog) => <span>{item.actor}</span> },
    { header: "IP Address", accessor: (item: SystemLog) => <span className="font-mono text-xs">{item.ipAddress}</span> },
    {
      header: "Severity",
      accessor: (item: SystemLog) => {
        const variants: Record<string, "success" | "warning" | "destructive"> = {
          Low: "success",
          Medium: "warning",
          High: "destructive",
        }
        return <Badge variant={variants[item.severity] || "secondary"}>{item.severity}</Badge>
      },
    },
    { header: "Timestamp", accessor: (item: SystemLog) => <span>{item.timestamp}</span> },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Super Admin Settings & Academics Config"
        description="Configure academic structures, campuses, class sections, and monitor application audit trails."
      />

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="w-full flex justify-start border-b dark:border-slate-800 mb-6 rounded-none bg-transparent p-0 h-auto gap-1">
          {[
            { id: "years", label: "Academic Years", icon: Calendar },
            { id: "campuses", label: "Campuses", icon: Building },
            { id: "classes", label: "Classes", icon: Layers },
            { id: "sections", label: "Sections", icon: ListFilter },
            { id: "audit", label: "System Logs", icon: Shield }
          ].map(tab => (
            <TabsTrigger key={tab.id} value={tab.id} className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 dark:text-slate-400 dark:hover:text-slate-200 dark:data-[state=active]:text-indigo-400 bg-transparent shadow-none flex items-center gap-1.5">
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </TabsTrigger>
          ))}
        </TabsList>

        <TabsContent value="years" className="space-y-4">
          <div className="flex justify-between items-center bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
            <span className="text-sm font-semibold text-slate-500">Configure Academic Year Terms</span>
            <Button size="sm" onClick={() => setIsYearOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              <PlusCircle className="mr-2 h-4 w-4" /> Add Academic Year
            </Button>
          </div>
          <DataTable
            columns={yearColumns}
            data={years}
            isLoading={isLoading}
            totalCount={years.length}
          />
        </TabsContent>

        <TabsContent value="campuses" className="space-y-4">
          <div className="flex justify-between items-center bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
            <span className="text-sm font-semibold text-slate-500">Manage Campus Locations</span>
            <Button size="sm" onClick={() => setIsCampusOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              <PlusCircle className="mr-2 h-4 w-4" /> Add Campus
            </Button>
          </div>
          <DataTable
            columns={campusColumns}
            data={campuses}
            isLoading={isLoading}
            totalCount={campuses.length}
          />
        </TabsContent>

        <TabsContent value="classes" className="space-y-4">
          <div className="flex justify-between items-center bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
            <span className="text-sm font-semibold text-slate-500">Academic Classes & Enrollment Thresholds</span>
            <Button size="sm" onClick={() => setIsClassOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              <PlusCircle className="mr-2 h-4 w-4" /> Add Class
            </Button>
          </div>
          <DataTable
            columns={classColumns}
            data={classes}
            isLoading={isLoading}
            totalCount={classes.length}
          />
        </TabsContent>

        <TabsContent value="sections" className="space-y-4">
          <div className="flex justify-between items-center bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
            <span className="text-sm font-semibold text-slate-500">Manage Class Sections</span>
            <Button size="sm" onClick={() => setIsSectionOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              <PlusCircle className="mr-2 h-4 w-4" /> Add Section
            </Button>
          </div>
          <DataTable
            columns={sectionColumns}
            data={sections}
            isLoading={isLoading}
            totalCount={sections.length}
          />
        </TabsContent>

        <TabsContent value="audit" className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
            <SearchBar onSearch={setSearchQuery} placeholder="Search logs by action or actor..." />
          </div>
          <DataTable
            columns={logColumns}
            data={filteredLogs}
            pageSize={10}
            totalCount={filteredLogs.length}
          />
        </TabsContent>
      </Tabs>

      {/* Add Year Drawer */}
      <Drawer isOpen={isYearOpen} onClose={() => setIsYearOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Add Academic Year</h3>
            <button onClick={() => setIsYearOpen(false)} className="text-slate-400 hover:text-slate-650">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleAddYear} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Start Date</label>
              <Input type="date" value={yearStart} onChange={(e) => setYearStart(e.target.value)} required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">End Date</label>
              <Input type="date" value={yearEnd} onChange={(e) => setYearEnd(e.target.value)} required />
            </div>
            <div className="flex items-center gap-2 pt-2">
              <input type="checkbox" id="active_check" checked={yearActive} onChange={(e) => setYearActive(e.target.checked)} className="rounded border-slate-350" />
              <label htmlFor="active_check" className="text-sm text-slate-600 dark:text-slate-300">Set as Active Academic Year</label>
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Configure Year"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsYearOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Add Campus Drawer */}
      <Drawer isOpen={isCampusOpen} onClose={() => setIsCampusOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Create Campus</h3>
            <button onClick={() => setIsCampusOpen(false)} className="text-slate-400 hover:text-slate-650">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleAddCampus} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Campus Name</label>
              <Input value={campusName} onChange={(e) => setCampusName(e.target.value)} placeholder="e.g. Apex Science Campus" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Campus Code</label>
              <Input value={campusCode} onChange={(e) => setCampusCode(e.target.value)} placeholder="e.g. APEX-SCI" required />
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Save Campus"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsCampusOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Add Class Drawer */}
      <Drawer isOpen={isClassOpen} onClose={() => setIsClassOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Configure Class</h3>
            <button onClick={() => setIsClassOpen(false)} className="text-slate-400 hover:text-slate-650">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleAddClass} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Class / Grade Name</label>
              <Input value={classNameInput} onChange={(e) => setClassNameInput(e.target.value)} placeholder="e.g. Grade 10" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Max Capacity</label>
              <Input type="number" value={classCapacity} onChange={(e) => setClassCapacity(e.target.value)} required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Campus Reference</label>
              <select 
                value={classCampusId} 
                onChange={(e) => setClassCampusId(e.target.value)}
                className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-hidden dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
              >
                {campuses.map(campus => (
                  <option key={campus.id} value={campus.id}>{campus.name}</option>
                ))}
              </select>
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Save Class"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsClassOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Add Section Drawer */}
      <Drawer isOpen={isSectionOpen} onClose={() => setIsSectionOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Configure Section</h3>
            <button onClick={() => setIsSectionOpen(false)} className="text-slate-400 hover:text-slate-650">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleAddSection} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Section Name</label>
              <Input value={secName} onChange={(e) => setSecName(e.target.value)} placeholder="e.g. Section A" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Class Mapping</label>
              <select 
                value={secClassId} 
                onChange={(e) => setSecClassId(e.target.value)}
                className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-hidden dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
              >
                {classes.map(cls => (
                  <option key={cls.id} value={cls.id}>{cls.name}</option>
                ))}
              </select>
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Save Section"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsSectionOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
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
