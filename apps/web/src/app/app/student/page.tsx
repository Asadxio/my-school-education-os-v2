"use client"

import * as React from "react"
import { useAuth } from "../../../context/AuthContext"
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
  CardContent,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
  KPICard,
  EmptyState,
  Skeleton
} from "../../../components/ui"
import { 
  PlusCircle, 
  X, 
  Edit, 
  Trash2, 
  UserCheck, 
  UserX, 
  ShieldAlert, 
  UserPlus, 
  Contact, 
  Calendar,
  Building,
  Heart,
  Search, Bell, Book, Home, BookOpen, Compass
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface Guardian {
  guardian_id: string
  first_name: string
  last_name: string
  relationship: string
  is_primary: boolean
  phone?: string
  email?: string
}

interface EmergencyContact {
  id: string
  name: string
  relationship: string
  phone: string
}

interface Student {
  id: string
  first_name: string
  last_name: string
  admission_number: string
  roll_number: string
  program_name: string
  status: string
  section_id: string
  phone: string
  created_at: string
}

interface SearchResponse {
  items: Student[]
  total: number
  skip: number
  limit: number
  has_more: boolean
}

function StudentSelfPortal({ userId }: { userId: string }) {
  const [activeTab, setActiveTab] = React.useState("dashboard")
  
  // Data states
  const [attendance, setAttendance] = React.useState<any[]>([])
  const [assignments, setAssignments] = React.useState<any[]>([])
  const [librarySearch, setLibrarySearch] = React.useState<any[]>([])
  const [libraryClearance, setLibraryClearance] = React.useState<any>(null)
  const [transportClearance, setTransportClearance] = React.useState<any>(null)
  const [hostelHistory, setHostelHistory] = React.useState<any[]>([])
  const [notifications, setNotifications] = React.useState<any[]>([])
  const [profile, setProfile] = React.useState<any>(null)
  const [guardians, setGuardians] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)
  const [libQ, setLibQ] = React.useState("")
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" | "info" | "warning" } | null>(null)

  const showToast = (message: string, type: "success" | "error" | "info" | "warning" = "info") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const fetchPortalData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [
        attRes,
        assignRes,
        libClearRes,
        transRes,
        hostelRes,
        notifRes,
        profRes,
        guardRes
      ] = await Promise.all([
        enterpriseFetch<any>(`/api/v1/attendance/records?person_id=${userId}&person_type=STUDENT&limit=20&skip=0`),
        enterpriseFetch<any>('/lms/assignments'),
        enterpriseFetch<any>(`/api/v1/library/clearance/${userId}`),
        enterpriseFetch<any>(`/api/v1/transport/clearance/${userId}`),
        enterpriseFetch<any>(`/hostel/allocations/history/${userId}`),
        enterpriseFetch<any>(`/api/v1/communication/notifications/${userId}`),
        enterpriseFetch<any>(`/api/v1/students/${userId}`),
        enterpriseFetch<any>(`/api/v1/students/${userId}/guardians`)
      ])

      setAttendance(attRes.data?.items || [])
      setAssignments(assignRes.data || [])
      setLibraryClearance(libClearRes.data)
      setTransportClearance(transRes.data)
      setHostelHistory(hostelRes.data || [])
      setNotifications(notifRes.data || [])
      setProfile(profRes.data)
      setGuardians(guardRes.data || [])
    } catch (e) {
      setError("Failed to load portal data.")
    } finally {
      setLoading(false)
    }
  }, [userId])

  React.useEffect(() => {
    fetchPortalData()
  }, [fetchPortalData])

  const handleLibrarySearch = async () => {
    const res = await enterpriseFetch<any>(`/api/v1/library/search?q=${libQ}&campus_id=default_campus`)
    if (res.success) {
      setLibrarySearch(res.data || [])
    }
  }

  const handleMarkRead = async (id: string) => {
    await enterpriseFetch(`/api/v1/communication/notifications/${id}/read`, { method: 'PATCH' })
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n))
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title="Student Portal" description="Loading your details..." />
        <div className="space-y-4">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
         <PageHeader title="Student Portal" />
         <Card className="p-8 text-center text-red-500">
           {error}
           <div className="mt-4">
             <Button onClick={fetchPortalData}>Retry</Button>
           </div>
         </Card>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={`Welcome, ${profile?.first_name || 'Student'}`} description="Your personal student portal." />
      
      <Tabs defaultValue="dashboard">
        <TabsList className="w-full flex justify-start border-b dark:border-slate-800 mb-4 rounded-none bg-transparent p-0 h-auto overflow-x-auto">
          <TabsTrigger value="dashboard" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">My Dashboard</TabsTrigger>
          <TabsTrigger value="attendance" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">My Attendance</TabsTrigger>
          <TabsTrigger value="assignments" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">Assignments</TabsTrigger>
          <TabsTrigger value="library" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">Library</TabsTrigger>
          <TabsTrigger value="transport" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">Transport</TabsTrigger>
          <TabsTrigger value="hostel" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">Hostel</TabsTrigger>
          <TabsTrigger value="notifications" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">Notifications</TabsTrigger>
          <TabsTrigger value="profile" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 shadow-none">My Profile</TabsTrigger>
        </TabsList>

        <TabsContent value="dashboard" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <KPICard title="Attendance" value="92%" description="This Semester" trend={{ value: "+0%", isPositive: true }} />
            <KPICard title="Pending Assignments" value={String(assignments.length)} description="Due Soon" trend={{ value: "0%", isPositive: true }} />
            <KPICard title="Books Borrowed" value={String(libraryClearance?.borrowed_books?.length || 0)} description="Library" trend={{ value: "0%", isPositive: true }} />
            <KPICard title="Upcoming Exams" value="2" description="Next 30 days" trend={{ value: "0%", isPositive: true }} />
          </div>
          <Card>
             <CardContent className="p-4">
               <h3 className="text-lg font-bold mb-2">Recent Notifications</h3>
               {notifications.slice(0, 3).map(n => (
                 <div key={n.id} className="p-2 border-b last:border-0">{n.message}</div>
               ))}
               {notifications.length === 0 && <EmptyState title="No notifications" description="You're all caught up." icon={Bell} />}
             </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="attendance" className="space-y-4">
           <DataTable 
             columns={[
               { header: "Date", accessor: (item: any) => new Date(item.date).toLocaleDateString() },
               { header: "Status", accessor: (item: any) => <Badge variant={item.status === 'PRESENT' ? 'success' : 'destructive'}>{item.status}</Badge> }
             ]}
             data={attendance}
             isLoading={loading}
             totalCount={attendance.length}
             pageSize={20}
             currentPage={1}
             onPageChange={() => {}}
           />
        </TabsContent>

        <TabsContent value="assignments" className="space-y-4">
          {assignments.length === 0 ? <EmptyState title="No Assignments" description="You have no pending assignments." icon={BookOpen} /> : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {assignments.map(a => (
                <Card key={a.id}>
                  <CardContent className="p-4">
                    <h4 className="font-bold">{a.title}</h4>
                    <p className="text-sm text-slate-500 mb-2">{a.description}</p>
                    <Badge>Due: {new Date(a.due_date).toLocaleDateString()}</Badge>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="library" className="space-y-4">
          <div className="flex gap-2 mb-4">
            <Input value={libQ} onChange={(e) => setLibQ(e.target.value)} placeholder="Search library..." />
            <Button onClick={handleLibrarySearch}>Search</Button>
          </div>
          {librarySearch.length > 0 && (
             <Card className="mb-4">
               <CardContent className="p-4 space-y-2">
                 <h4 className="font-bold border-b pb-2">Search Results</h4>
                 {librarySearch.map(b => <div key={b.id}>{b.title} - {b.author}</div>)}
               </CardContent>
             </Card>
          )}
          <Card>
            <CardContent className="p-4">
              <h4 className="font-bold mb-2">My Clearance Status</h4>
              <p>Fines: ${libraryClearance?.fines || 0}</p>
              <p>Borrowed Books: {libraryClearance?.borrowed_books?.length || 0}</p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="transport" className="space-y-4">
          <Card>
            <CardContent className="p-4">
               <h4 className="font-bold mb-2">Transport Allocation</h4>
               {transportClearance?.allocated ? (
                 <>
                   <p>Route: {transportClearance.route_name}</p>
                   <p>Pickup Stop: {transportClearance.pickup_stop}</p>
                   <p>Vehicle: {transportClearance.vehicle_number}</p>
                 </>
               ) : (
                 <EmptyState title="No Transport" description="You are not allocated to any transport route." icon={Compass} />
               )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="hostel" className="space-y-4">
           {hostelHistory.length === 0 ? <EmptyState title="No Hostel" description="No hostel allocations found." icon={Home} /> : (
             <DataTable 
               columns={[
                 { header: "Room", accessor: (item: any) => item.room_number },
                 { header: "Start Date", accessor: (item: any) => new Date(item.start_date).toLocaleDateString() },
                 { header: "End Date", accessor: (item: any) => item.end_date ? new Date(item.end_date).toLocaleDateString() : 'Current' }
               ]}
               data={hostelHistory}
               isLoading={false}
               totalCount={hostelHistory.length}
               pageSize={20}
               currentPage={1}
               onPageChange={() => {}}
             />
           )}
        </TabsContent>

        <TabsContent value="notifications" className="space-y-4">
          {notifications.length === 0 ? <EmptyState title="No notifications" description="You have no notifications." icon={Bell} /> : (
            notifications.map(n => (
              <Card key={n.id} className={n.is_read ? 'opacity-75' : ''}>
                <CardContent className="p-4 flex justify-between items-center">
                  <div>
                    <h4 className="font-bold">{n.title}</h4>
                    <p className="text-sm">{n.message}</p>
                  </div>
                  {!n.is_read && <Button size="sm" onClick={() => handleMarkRead(n.id)}>Mark Read</Button>}
                </CardContent>
              </Card>
            ))
          )}
        </TabsContent>

        <TabsContent value="profile" className="space-y-4">
          <Card>
            <CardContent className="p-4 space-y-2">
              <h3 className="text-lg font-bold">Personal Info</h3>
              <p><strong>Name:</strong> {profile?.first_name} {profile?.last_name}</p>
              <p><strong>Roll No:</strong> {profile?.roll_number}</p>
              <p><strong>Program:</strong> {profile?.program_name}</p>
              <p><strong>Phone:</strong> {profile?.phone}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 space-y-2">
              <h3 className="text-lg font-bold">Guardians</h3>
              {guardians.length === 0 ? <p className="text-sm text-slate-500">No guardians listed.</p> : (
                guardians.map(g => (
                  <div key={g.guardian_id} className="border-b pb-2 mb-2 last:border-0 last:mb-0 last:pb-0">
                    <p>{g.first_name} {g.last_name} ({g.relationship})</p>
                    <p className="text-sm text-slate-500">{g.phone} | {g.email}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
      {toast && (
        <div className="fixed bottom-4 right-4 z-50">
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        </div>
      )}
    </PageContainer>
  )
}

export default function StudentPage() {
  const { user } = useAuth()
  


  const [data, setData] = React.useState<Student[]>([])
  const [totalCount, setTotalCount] = React.useState(0)
  const [searchQuery, setSearchQuery] = React.useState("")
  const [statusFilter, setStatusFilter] = React.useState("")
  const [currentPage, setCurrentPage] = React.useState(1)
  const [isLoading, setIsLoading] = React.useState(false)
  const [selectedStudentIds, setSelectedStudentIds] = React.useState<string[]>([])
  
  // Detail Drawer state
  const [isDetailOpen, setIsDetailOpen] = React.useState(false)
  const [selectedStudent, setSelectedStudent] = React.useState<Student | null>(null)
  
  // Create / Edit student state
  const [isCreateOpen, setIsCreateOpen] = React.useState(false)
  const [isEditMode, setIsEditMode] = React.useState(false)
  const [formFirstName, setFormFirstName] = React.useState("")
  const [formLastName, setFormLastName] = React.useState("")
  const [formRollNo, setFormRollNo] = React.useState("")
  const [formPhone, setFormPhone] = React.useState("")
  const [formProgram, setFormProgram] = React.useState("")
  const [formSection, setFormSection] = React.useState("")
  const [isSubmitting, setIsSubmitting] = React.useState(false)

  // Sub-tab states (Guardians & Contacts)
  const [guardians, setGuardians] = React.useState<Guardian[]>([])
  const [emergencyContacts, setEmergencyContacts] = React.useState<EmergencyContact[]>([])
  
  // Guardian / Contact form states
  const [newGuardianFirstName, setNewGuardianFirstName] = React.useState("")
  const [newGuardianLastName, setNewGuardianLastName] = React.useState("")
  const [newGuardianPhone, setNewGuardianPhone] = React.useState("")
  const [newGuardianEmail, setNewGuardianEmail] = React.useState("")
  const [newGuardianRelation, setNewGuardianRelation] = React.useState("FATHER")
  
  const [newContactName, setNewContactName] = React.useState("")
  const [newContactRelation, setNewContactRelation] = React.useState("FRIEND")
  const [newContactPhone, setNewContactPhone] = React.useState("")

  // Toast
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" | "info" | "warning" } | null>(null)

  const pageSize = 10

  const showToast = (message: string, type: "success" | "error" | "info" | "warning" = "info") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const fetchStudents = React.useCallback(async () => {
    setIsLoading(true)
    const skip = (currentPage - 1) * pageSize
    let url = `/api/v1/students/search?skip=${skip}&limit=${pageSize}`
    if (searchQuery) url += `&q=${encodeURIComponent(searchQuery)}`
    if (statusFilter) url += `&status=${encodeURIComponent(statusFilter)}`

    const res = await enterpriseFetch<SearchResponse>(url)
    if (res.success && res.data) {
      setData(res.data.items)
      setTotalCount(res.data.total)
    } else {
      showToast(res.message || "Failed to fetch student directory", "error")
    }
    setIsLoading(false)
  }, [currentPage, searchQuery, statusFilter])

  React.useEffect(() => {
    fetchStudents()
  }, [fetchStudents])

  if (user?.role === 'student' && user?.id) {
    return <StudentSelfPortal userId={user.id} />
  }

  const handleFilterChange = (name: string, value: string) => {
    if (name === "status") {
      setStatusFilter(value)
      setCurrentPage(1)
    }
  }

  const fetchStudentSubDetails = async (studentId: string) => {
    // Guardians
    const resGuardians = await enterpriseFetch<Guardian[]>(`/api/v1/students/${studentId}/guardians`)
    if (resGuardians.success && resGuardians.data) {
      setGuardians(resGuardians.data)
    } else {
      setGuardians([])
    }
  }

  const handleSelectStudent = (student: Student) => {
    setSelectedStudent(student)
    fetchStudentSubDetails(student.id)
    setIsDetailOpen(true)
  }

  // Create Student
  const handleSaveStudent = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsSubmitting(true)
    
    const payload = {
      first_name: formFirstName,
      last_name: formLastName,
      roll_number: formRollNo || undefined,
      phone: formPhone || undefined,
      program_name: formProgram || undefined,
      section_id: formSection || undefined
    }

    let res
    if (isEditMode && selectedStudent) {
      res = await enterpriseFetch<Student>(`/api/v1/students/${selectedStudent.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload)
      })
    } else {
      res = await enterpriseFetch<Student>("/api/v1/students", {
        method: "POST",
        body: JSON.stringify(payload)
      })
    }

    if (res.success && res.data) {
      showToast(isEditMode ? "Student updated successfully" : "Student enrolled successfully", "success")
      setIsCreateOpen(false)
      // Reset
      setFormFirstName("")
      setFormLastName("")
      setFormRollNo("")
      setFormPhone("")
      setFormProgram("")
      setFormSection("")
      fetchStudents()
    } else {
      showToast(res.message || "Failed to save student record", "error")
    }
    setIsSubmitting(false)
  }

  const handleOpenEdit = (student: Student) => {
    setSelectedStudent(student)
    setFormFirstName(student.first_name || "")
    setFormLastName(student.last_name || "")
    setFormRollNo(student.roll_number || "")
    setFormPhone(student.phone || "")
    setFormProgram(student.program_name || "")
    setFormSection(student.section_id || "")
    setIsEditMode(true)
    setIsCreateOpen(true)
  }

  // Bulk Operations
  const handleBulkAction = async (action: "archive" | "restore") => {
    if (selectedStudentIds.length === 0) return
    setIsLoading(true)
    const res = await enterpriseFetch<Student[]>(`/api/v1/students/bulk/${action}`, {
      method: "POST",
      body: JSON.stringify({ student_ids: selectedStudentIds })
    })
    if (res.success) {
      showToast(`Successfully performed bulk ${action} on ${selectedStudentIds.length} students`, "success")
      setSelectedStudentIds([])
      fetchStudents()
    } else {
      showToast(res.message || `Bulk ${action} failed`, "error")
    }
    setIsLoading(false)
  }

  // Single Actions
  const handleSingleAction = async (action: "archive" | "restore" | "suspend" | "reactivate") => {
    if (!selectedStudent) return
    setIsSubmitting(true)
    const res = await enterpriseFetch<Student>(`/api/v1/students/${selectedStudent.id}/${action}`, {
      method: "POST"
    })
    if (res.success && res.data) {
      showToast(`Student status updated to ${res.data.status}`, "success")
      setSelectedStudent(res.data)
      fetchStudents()
    } else {
      showToast(res.message || `Failed to perform ${action}`, "error")
    }
    setIsSubmitting(false)
  }

  // Add Guardian
  const handleAddGuardian = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedStudent || !newGuardianFirstName || !newGuardianLastName) return
    setIsSubmitting(true)

    // First create the guardian profile
    const guardianRes = await enterpriseFetch<{ id: string }>("/api/v1/guardians", {
      method: "POST",
      body: JSON.stringify({
        first_name: newGuardianFirstName,
        last_name: newGuardianLastName,
        phone: newGuardianPhone || undefined,
        email: newGuardianEmail || undefined
      })
    })

    if (guardianRes.success && guardianRes.data) {
      const gId = guardianRes.data.id
      // Link guardian to student
      const linkRes = await enterpriseFetch<Guardian>(`/api/v1/students/${selectedStudent.id}/guardians`, {
        method: "POST",
        body: JSON.stringify({
          guardian_id: gId,
          relationship: newGuardianRelation,
          is_primary: guardians.length === 0 // primary if first
        })
      })

      if (linkRes.success) {
        showToast("Guardian added and linked successfully", "success")
        // Reset forms
        setNewGuardianFirstName("")
        setNewGuardianLastName("")
        setNewGuardianPhone("")
        setNewGuardianEmail("")
        fetchStudentSubDetails(selectedStudent.id)
      } else {
        showToast(linkRes.message || "Failed to link guardian", "error")
      }
    } else {
      showToast(guardianRes.message || "Failed to create guardian profile", "error")
    }
    setIsSubmitting(false)
  }

  // Add Emergency Contact
  const handleAddEmergencyContact = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedStudent || !newContactName || !newContactPhone) return
    setIsSubmitting(true)
    const res = await enterpriseFetch<EmergencyContact>(`/api/v1/students/${selectedStudent.id}/emergency-contacts`, {
      method: "POST",
      body: JSON.stringify({
        name: newContactName,
        relationship: newContactRelation,
        phone: newContactPhone
      })
    })
    if (res.success && res.data) {
      showToast("Emergency contact added successfully", "success")
      setNewContactName("")
      setNewContactPhone("")
      setEmergencyContacts([...emergencyContacts, res.data])
    } else {
      showToast(res.message || "Failed to add emergency contact", "error")
    }
    setIsSubmitting(false)
  }

  const columns = [
    {
      header: "",
      accessor: (item: Student) => (
        <input
          type="checkbox"
          checked={selectedStudentIds.includes(item.id)}
          className="rounded border-slate-300 dark:border-slate-800 text-indigo-600 focus:ring-indigo-500 h-4 w-4"
          onChange={(e) => {
            if (e.target.checked) {
              setSelectedStudentIds([...selectedStudentIds, item.id])
            } else {
              setSelectedStudentIds(selectedStudentIds.filter(id => id !== item.id))
            }
          }}
        />
      )
    },
    {
      header: "Student",
      accessor: (item: Student) => (
        <div className="flex flex-col">
          <span className="font-semibold text-slate-900 dark:text-slate-100">{item.first_name} {item.last_name}</span>
          <span className="text-xs text-slate-500 dark:text-slate-400">Adm No: {item.admission_number || "-"}</span>
        </div>
      )
    },
    { header: "Roll No", accessor: (item: Student) => <span>{item.roll_number || "-"}</span> },
    { header: "Program / Grade", accessor: (item: Student) => <span>{item.program_name || "-"}</span> },
    {
      header: "Status",
      accessor: (item: Student) => {
        const variants: Record<string, "success" | "warning" | "destructive" | "secondary"> = {
          ACTIVE: "success",
          INACTIVE: "secondary",
          SUSPENDED: "warning",
          GRADUATED: "secondary"
        }
        return <Badge variant={variants[item.status] || "secondary"}>{item.status}</Badge>
      }
    },
    {
      header: "Actions",
      accessor: (item: Student) => (
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => handleOpenEdit(item)}>
            <Edit className="h-3.5 w-3.5" />
          </Button>
          <Button size="sm" variant="outline" onClick={() => handleSelectStudent(item)}>
            Manage
          </Button>
        </div>
      )
    }
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Student Directory"
        description="Search, view, and manage student enrollments, academic details, and relationships."
        actions={
          <Button size="sm" onClick={() => { setIsEditMode(false); setIsCreateOpen(true); }} className="bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs">
            <PlusCircle className="mr-2 h-4 w-4" />
            Add Student
          </Button>
        }
      />

      {/* Query Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <SearchBar onSearch={(q) => { setSearchQuery(q); setCurrentPage(1); }} placeholder="Search by name, roll number, or phone..." />
        <FilterPanel
          fields={[
            {
              name: "status",
              label: "Status",
              options: [
                { label: "Active", value: "ACTIVE" },
                { label: "Inactive", value: "INACTIVE" },
                { label: "Suspended", value: "SUSPENDED" },
                { label: "Graduated", value: "GRADUATED" },
              ]
            }
          ]}
          selectedFilters={{ status: statusFilter }}
          onFilterChange={handleFilterChange}
        />
      </div>

      {/* Bulk actions status panel */}
      {selectedStudentIds.length > 0 && (
        <div className="flex items-center gap-3 bg-indigo-50 dark:bg-indigo-950/20 border border-indigo-200 dark:border-indigo-900/50 p-3 rounded-lg text-sm text-indigo-800 dark:text-indigo-300">
          <span>{selectedStudentIds.length} students selected</span>
          <Button size="sm" variant="outline" className="border-indigo-300 text-indigo-800 bg-white" onClick={() => handleBulkAction("archive")}>
            Bulk Archive
          </Button>
          <Button size="sm" variant="outline" className="border-indigo-300 text-indigo-800 bg-white" onClick={() => handleBulkAction("restore")}>
            Bulk Restore
          </Button>
          <button onClick={() => setSelectedStudentIds([])} className="ml-auto text-indigo-500 hover:text-indigo-700 font-semibold">Clear Selection</button>
        </div>
      )}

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

      {/* Add / Edit Student Drawer */}
      <Drawer isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
              {isEditMode ? "Edit Student Details" : "Enroll New Student"}
            </h3>
            <button onClick={() => setIsCreateOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleSaveStudent} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">First Name</label>
              <Input value={formFirstName} onChange={(e) => setFormFirstName(e.target.value)} placeholder="First name" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Last Name</label>
              <Input value={formLastName} onChange={(e) => setFormLastName(e.target.value)} placeholder="Last name" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Roll Number</label>
              <Input value={formRollNo} onChange={(e) => setFormRollNo(e.target.value)} placeholder="e.g. ROLL-01" />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Phone Number</label>
              <Input value={formPhone} onChange={(e) => setFormPhone(e.target.value)} placeholder="Contact number" />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Academic Program / Grade</label>
              <Input value={formProgram} onChange={(e) => setFormProgram(e.target.value)} placeholder="e.g. Grade 10-A" />
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Save Changes"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsCreateOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Details, Guardians & Contacts Drawer */}
      <Drawer isOpen={isDetailOpen} onClose={() => setIsDetailOpen(false)} side="right" className="w-[500px] flex flex-col h-full justify-between overflow-y-auto">
        {selectedStudent && (
          <div className="space-y-6">
            <div className="flex items-center justify-between border-b pb-4 dark:border-slate-800">
              <div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
                  {selectedStudent.first_name} {selectedStudent.last_name}
                </h3>
                <span className="text-xs text-slate-500">Admission No: {selectedStudent.admission_number || "Pending"}</span>
              </div>
              <button onClick={() => setIsDetailOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="h-5 w-5" />
              </button>
            </div>

            <Tabs defaultValue="profile">
              <TabsList className="w-full flex justify-start border-b dark:border-slate-800 mb-4 rounded-none bg-transparent p-0 h-auto">
                <TabsTrigger value="profile" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 dark:text-slate-400 dark:hover:text-slate-200 dark:data-[state=active]:text-indigo-400 bg-transparent shadow-none">
                  Profile
                </TabsTrigger>
                <TabsTrigger value="guardians" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 dark:text-slate-400 dark:hover:text-slate-200 dark:data-[state=active]:text-indigo-400 bg-transparent shadow-none">
                  Guardians
                </TabsTrigger>
                <TabsTrigger value="contacts" className="rounded-none border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 dark:text-slate-400 dark:hover:text-slate-200 dark:data-[state=active]:text-indigo-400 bg-transparent shadow-none">
                  Emergency Contacts
                </TabsTrigger>
              </TabsList>

              <TabsContent value="profile" className="space-y-6">
                <Card className="bg-slate-50 dark:bg-slate-950 border-0">
                  <CardContent className="p-4 space-y-3 text-sm">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-500 font-medium">Roll Number</span>
                      <span className="text-slate-800 dark:text-slate-200 font-semibold">{selectedStudent.roll_number || "-"}</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-slate-500 font-medium">Program / Grade</span>
                      <span className="text-slate-800 dark:text-slate-200">{selectedStudent.program_name || "-"}</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-slate-500 font-medium">Phone</span>
                      <span className="text-slate-800 dark:text-slate-200">{selectedStudent.phone || "-"}</span>
                    </div>
                    <div className="flex justify-between items-center pt-2 border-t border-slate-200 dark:border-slate-800">
                      <span className="text-slate-500 font-medium">Enrollment Status</span>
                      <Badge>{selectedStudent.status}</Badge>
                    </div>
                  </CardContent>
                </Card>

                {/* Status Transitions */}
                <div className="space-y-3 border-t pt-4 dark:border-slate-800">
                  <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Status Operations</h4>
                  <div className="grid grid-cols-2 gap-2">
                    {selectedStudent.status === "ACTIVE" ? (
                      <>
                        <Button onClick={() => handleSingleAction("archive")} variant="outline" className="text-red-500 border-red-200 hover:bg-red-50">
                          <UserX className="h-4 w-4 mr-2" /> Archive
                        </Button>
                        <Button onClick={() => handleSingleAction("suspend")} variant="outline" className="text-amber-500 border-amber-200 hover:bg-amber-50">
                          <ShieldAlert className="h-4 w-4 mr-2" /> Suspend
                        </Button>
                      </>
                    ) : (
                      <>
                        <Button onClick={() => handleSingleAction("restore")} variant="outline" className="text-emerald-500 border-emerald-200 hover:bg-emerald-50">
                          <UserCheck className="h-4 w-4 mr-2" /> Activate / Restore
                        </Button>
                        {selectedStudent.status === "SUSPENDED" && (
                          <Button onClick={() => handleSingleAction("reactivate")} variant="outline" className="text-indigo-500 border-slate-200">
                            Reactivate
                          </Button>
                        )}
                      </>
                    )}
                  </div>
                </div>
              </TabsContent>

              <TabsContent value="guardians" className="space-y-6">
                {/* Add Guardian Form */}
                <form onSubmit={handleAddGuardian} className="space-y-3 p-4 border border-slate-200 dark:border-slate-800 rounded-lg">
                  <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1">
                    <UserPlus className="h-4 w-4 text-indigo-500" /> Link New Guardian
                  </h4>
                  <div className="grid grid-cols-2 gap-2">
                    <Input value={newGuardianFirstName} onChange={(e) => setNewGuardianFirstName(e.target.value)} placeholder="First Name" required />
                    <Input value={newGuardianLastName} onChange={(e) => setNewGuardianLastName(e.target.value)} placeholder="Last Name" required />
                  </div>
                  <Input value={newGuardianPhone} onChange={(e) => setNewGuardianPhone(e.target.value)} placeholder="Phone Number" />
                  <Input type="email" value={newGuardianEmail} onChange={(e) => setNewGuardianEmail(e.target.value)} placeholder="Email Address" />
                  <div className="grid grid-cols-2 gap-2">
                    <select 
                      value={newGuardianRelation} 
                      onChange={(e) => setNewGuardianRelation(e.target.value)}
                      className="rounded-md border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-hidden dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
                    >
                      <option value="FATHER">Father</option>
                      <option value="MOTHER">Mother</option>
                      <option value="GUARDIAN">Guardian</option>
                    </select>
                    <Button type="submit" className="bg-indigo-600 text-white" disabled={isSubmitting}>
                      {isSubmitting ? <Spinner size="sm" /> : "Link Guardian"}
                    </Button>
                  </div>
                </form>

                {/* Guardians List */}
                <div className="space-y-3">
                  <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Linked Guardians</h4>
                  {guardians.length > 0 ? (
                    guardians.map((g) => (
                      <div key={g.guardian_id} className="p-3 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-lg flex items-center justify-between text-sm">
                        <div className="flex flex-col">
                          <span className="font-semibold text-slate-850 dark:text-slate-150">
                            {g.first_name} {g.last_name}
                          </span>
                          <span className="text-xs text-slate-500">Relation: {g.relationship}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          {g.is_primary ? (
                            <Badge variant="success">Primary</Badge>
                          ) : (
                            <Button 
                              size="sm" 
                              variant="outline"
                              onClick={async () => {
                                const res = await enterpriseFetch(`/api/v1/students/${selectedStudent.id}/guardians/${g.guardian_id}/primary`, { method: "PATCH" })
                                if (res.success) {
                                  showToast("Primary guardian successfully updated", "success")
                                  fetchStudentSubDetails(selectedStudent.id)
                                }
                              }}
                            >
                              Make Primary
                            </Button>
                          )}
                          <Button 
                            size="sm" 
                            variant="secondary"
                            className="text-red-500"
                            onClick={async () => {
                              const res = await enterpriseFetch(`/api/v1/students/${selectedStudent.id}/guardians/${g.guardian_id}`, { method: "DELETE" })
                              if (res.success) {
                                showToast("Guardian relationship removed", "success")
                                fetchStudentSubDetails(selectedStudent.id)
                              }
                            }}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-slate-400 text-center py-2">No linked guardians found</p>
                  )}
                </div>
              </TabsContent>

              <TabsContent value="contacts" className="space-y-6">
                {/* Add Contact Form */}
                <form onSubmit={handleAddEmergencyContact} className="space-y-3 p-4 border border-slate-200 dark:border-slate-800 rounded-lg">
                  <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1">
                    <Contact className="h-4 w-4 text-indigo-500" /> Add Emergency Contact
                  </h4>
                  <Input value={newContactName} onChange={(e) => setNewContactName(e.target.value)} placeholder="Full Name" required />
                  <Input value={newContactPhone} onChange={(e) => setNewContactPhone(e.target.value)} placeholder="Phone Number" required />
                  <div className="grid grid-cols-2 gap-2">
                    <select 
                      value={newContactRelation} 
                      onChange={(e) => setNewContactRelation(e.target.value)}
                      className="rounded-md border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-hidden dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
                    >
                      <option value="FRIEND">Friend</option>
                      <option value="NEIGHBOR">Neighbor</option>
                      <option value="RELATIVE">Relative</option>
                    </select>
                    <Button type="submit" className="bg-indigo-600 text-white" disabled={isSubmitting}>
                      {isSubmitting ? <Spinner size="sm" /> : "Save Contact"}
                    </Button>
                  </div>
                </form>

                {/* Emergency Contacts List */}
                <div className="space-y-3">
                  <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Contacts List</h4>
                  {emergencyContacts.length > 0 ? (
                    emergencyContacts.map((c, idx) => (
                      <div key={idx} className="p-3 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-lg flex items-center justify-between text-sm">
                        <div className="flex flex-col">
                          <span className="font-semibold text-slate-800 dark:text-slate-200">{c.name}</span>
                          <span className="text-xs text-slate-400">Phone: {c.phone}</span>
                        </div>
                        <Badge variant="secondary">{c.relationship}</Badge>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-slate-400 text-center py-2">No emergency contacts registered yet</p>
                  )}
                </div>
              </TabsContent>
            </Tabs>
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
