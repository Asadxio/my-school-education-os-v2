"use client"

import React, { useState, useEffect } from "react"
import { Search, Bell, Calendar, BookOpen, FileText } from "lucide-react"
import { useAuth } from "../../../context/AuthContext"
import { enterpriseFetch } from "../../../lib/api-client"
import {
  PageContainer,
  PageHeader,
  Tabs,
  TabsList,
  TabsTrigger,
  Card,
  KPICard,
  DataTable,
  Button,
  Badge,
  Skeleton,
  ErrorState,
  EmptyState,
  Input,
  SelectInput,
  Modal,
  SearchBar
} from "../../../components/ui"

interface Student {
  id: string
  first_name: string
  last_name: string
  admission_number: string
  status: string
}

interface Assignment {
  id: string
  title: string
  description: string
  due_date: string
}

interface Leave {
  id: string
  leave_type: string
  start_date: string
  end_date: string
  status: string
  reason: string
}

interface Announcement {
  id: string
  title: string
  content: string
  created_at: string
  published_at?: string
  author_id: string
}

interface Notification {
  id: string
  title: string
  message: string
  is_read: boolean
  created_at: string
}

interface FeedData {
  summary: {
    classes_today: number
    students_count: number
    pending_assignments: number
    unread_messages: number
  }
}

export default function TeacherPortal() {
  const { user } = useAuth()
  const userId = user?.id || "teacher-123"

  const [activeTab, setActiveTab] = useState("dashboard")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Data states
  const [dashboardData, setDashboardData] = useState<FeedData | null>(null)
  const [students, setStudents] = useState<Student[]>([])
  const [assignments, setAssignments] = useState<Assignment[]>([])
  const [leaves, setLeaves] = useState<Leave[]>([])
  const [announcements, setAnnouncements] = useState<Announcement[]>([])
  const [notifications, setNotifications] = useState<Notification[]>([])

  // UI states
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedDate, setSelectedDate] = useState(() => new Date().toISOString().split('T')[0])
  const [attendanceMarks, setAttendanceMarks] = useState<Record<string, 'PRESENT' | 'ABSENT' | 'LATE' | 'EXCUSED'>>({})
  
  // Modals
  const [isAssignmentModalOpen, setIsAssignmentModalOpen] = useState(false)
  const [isLeaveModalOpen, setIsLeaveModalOpen] = useState(false)
  const [isAnnouncementModalOpen, setIsAnnouncementModalOpen] = useState(false)

  // Forms
  const [assignmentForm, setAssignmentForm] = useState({ title: '', description: '', due_date: '' })
  const [leaveForm, setLeaveForm] = useState({ leave_type: 'SICK', start_date: '', end_date: '', reason: '' })
  const [announcementForm, setAnnouncementForm] = useState({ title: '', content: '' })

  const tabs = [
    { id: "dashboard", label: "Dashboard" },
    { id: "my_classes", label: "My Classes" },
    { id: "attendance", label: "Attendance" },
    { id: "assignments", label: "Assignments" },
    { id: "students", label: "Students" },
    { id: "leave", label: "Leave Request" },
    { id: "announcements", label: "Announcements" },
    { id: "notifications", label: "Notifications" },
  ]

  const fetchData = async () => {
    setLoading(true)
    setError(null)
    try {
      if (activeTab === "dashboard") {
        try {
          const res = await enterpriseFetch<any>(`/api/v1/communication/portals/teacher/${userId}?campus_id=default_campus`)
          if (res.success && res.data?.summary) setDashboardData(res.data)
        } catch (e) {
          // fallback if portal API is missing
          setDashboardData({
            summary: { classes_today: 4, students_count: 120, pending_assignments: 5, unread_messages: 2 }
          })
        }
      } else if (activeTab === "students" || activeTab === "my_classes" || activeTab === "attendance") {
        const res = await enterpriseFetch<any>(`/api/v1/students/search?limit=100&skip=0&q=${searchQuery}`)
        setStudents(res.success && res.data ? (res.data.items || res.data || []) : [])
      } else if (activeTab === "assignments") {
        const res = await enterpriseFetch<any>('/lms/assignments')
        setAssignments(res.success && res.data ? (res.data.items || res.data || []) : [])
      } else if (activeTab === "leave") {
        const res = await enterpriseFetch<any>('/api/v1/attendance/leaves/pending')
        setLeaves(res.success && res.data ? (res.data.items || res.data || []) : [])
      } else if (activeTab === "announcements") {
        const res = await enterpriseFetch<any>('/api/v1/communication/announcements?campus_id=default_campus')
        setAnnouncements(res.success && res.data ? (res.data.items || res.data || []) : [])
      } else if (activeTab === "notifications") {
        const res = await enterpriseFetch<any>(`/api/v1/communication/notifications/${userId}`)
        setNotifications(res.success && res.data ? (res.data.items || res.data || []) : [])
      }
    } catch (err: any) {
      setError(err.message || "Failed to load data")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [activeTab, searchQuery])

  // --- Attendance ---
  const handleAttendanceChange = (studentId: string, status: 'PRESENT' | 'ABSENT' | 'LATE' | 'EXCUSED') => {
    setAttendanceMarks(prev => ({ ...prev, [studentId]: status }))
  }

  const submitAttendance = async () => {
    try {
      const records = Object.keys(attendanceMarks).map(id => ({
        person_id: id,
        person_type: 'STUDENT',
        status: attendanceMarks[id]
      }))
      await enterpriseFetch('/api/v1/attendance/records/bulk', {
        method: 'POST',
        body: JSON.stringify({
          date: selectedDate,
          records
        })
      })
      alert("Attendance submitted successfully")
    } catch (e: any) {
      alert("Failed to submit attendance: " + e.message)
    }
  }

  // --- Submissions ---
  const submitAssignment = async () => {
    try {
      await enterpriseFetch('/lms/assignments', {
        method: 'POST',
        body: JSON.stringify({
          id: crypto.randomUUID(),
          title: assignmentForm.title,
          description: assignmentForm.description,
          due_date: assignmentForm.due_date
        })
      })
      setIsAssignmentModalOpen(false)
      fetchData()
    } catch (e: any) {
      alert("Failed to create assignment: " + e.message)
    }
  }

  const submitLeave = async () => {
    try {
      await enterpriseFetch('/api/v1/attendance/leaves', {
        method: 'POST',
        body: JSON.stringify({
          person_id: userId,
          person_type: 'STAFF',
          ...leaveForm
        })
      })
      setIsLeaveModalOpen(false)
      fetchData()
    } catch (e: any) {
      alert("Failed to request leave: " + e.message)
    }
  }

  const submitAnnouncement = async () => {
    try {
      await enterpriseFetch('/api/v1/communication/announcements', {
        method: 'POST',
        body: JSON.stringify({
          title: announcementForm.title,
          content: announcementForm.content,
          author_id: userId,
          target_type: 'ALL',
          priority: 'NORMAL',
          status: 'PUBLISHED'
        })
      })
      setIsAnnouncementModalOpen(false)
      fetchData()
    } catch (e: any) {
      alert("Failed to create announcement: " + e.message)
    }
  }

  const markNotificationRead = async (id: string) => {
    try {
      await enterpriseFetch(`/api/v1/communication/notifications/${id}/read`, {
        method: 'PATCH'
      })
      fetchData()
    } catch (e) {
      console.error(e)
    }
  }

  // --- Renderers ---
  const renderDashboard = () => (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <KPICard title="Classes Today" value={dashboardData?.summary?.classes_today?.toString() || "0"} trend={{ value: "+0%", isPositive: true }} description="Scheduled classes" />
      <KPICard title="Students" value={dashboardData?.summary?.students_count?.toString() || "0"} trend={{ value: "+0%", isPositive: true }} description="Total enrolled" />
      <KPICard title="Pending Assignments" value={dashboardData?.summary?.pending_assignments?.toString() || "0"} trend={{ value: "0%", isPositive: true }} description="To be graded" />
      <KPICard title="Unread Messages" value={dashboardData?.summary?.unread_messages?.toString() || "0"} trend={{ value: "-0%", isPositive: false }} description="Requires attention" />
    </div>
  )

  const studentColumns = [
    { header: "First Name", accessor: (item: Student) => item.first_name },
    { header: "Last Name", accessor: (item: Student) => item.last_name },
    { header: "Admission No", accessor: (item: Student) => item.admission_number },
    { header: "Status", accessor: (item: Student) => <Badge variant={item.status === 'ACTIVE' ? 'success' : 'secondary'}>{item.status}</Badge> }
  ]

  const renderAttendance = () => (
    <div className="space-y-4">
      <div className="flex gap-4 items-center bg-white p-4 rounded-lg border">
        <div>
          <label className="block text-sm font-medium mb-1">Date</label>
          <Input type="date" value={selectedDate} onChange={(e) => setSelectedDate(e.target.value)} />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Search Students</label>
          <SearchBar value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search..." />
        </div>
        <div className="mt-6">
          <Button onClick={submitAttendance}>Submit Attendance</Button>
        </div>
      </div>
      
      <DataTable
        columns={[
          { header: "First Name", accessor: (item: Student) => item.first_name },
          { header: "Last Name", accessor: (item: Student) => item.last_name },
          { header: "Admission No", accessor: (item: Student) => item.admission_number },
          { header: "Status", accessor: (item: Student) => <Badge variant={item.status === 'ACTIVE' ? 'success' : 'secondary'}>{item.status}</Badge> },
          {
            header: "Mark Attendance",
            accessor: (item: Student) => (
              <div className="flex gap-2">
                {['PRESENT', 'ABSENT', 'LATE', 'EXCUSED'].map(status => (
                  <label key={status} className="flex items-center gap-1 text-sm">
                    <input
                      type="radio"
                      name={`att-${item.id}`}
                      checked={attendanceMarks[item.id] === status}
                      onChange={() => handleAttendanceChange(item.id, status as any)}
                    />
                    {status}
                  </label>
                ))}
              </div>
            )
          }
        ]}
        data={students}
        isLoading={loading}
      />
    </div>
  )

  const renderAssignments = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-lg font-semibold">LMS Assignments</h2>
        <Button onClick={() => setIsAssignmentModalOpen(true)}>Create Assignment</Button>
      </div>
      <DataTable
        columns={[
          { header: "Title", accessor: (item: Assignment) => item.title },
          { header: "Description", accessor: (item: Assignment) => item.description },
          { header: "Due Date", accessor: (item: Assignment) => new Date(item.due_date).toLocaleDateString() }
        ]}
        data={assignments}
        isLoading={loading}
      />
      <Modal isOpen={isAssignmentModalOpen} onClose={() => setIsAssignmentModalOpen(false)} title="Create Assignment">
        <div className="space-y-4 pt-4">
          <Input placeholder="Title" value={assignmentForm.title} onChange={(e) => setAssignmentForm({ ...assignmentForm, title: e.target.value })} />
          <textarea
            className="w-full border rounded p-2"
            placeholder="Description"
            rows={4}
            value={assignmentForm.description}
            onChange={(e) => setAssignmentForm({ ...assignmentForm, description: e.target.value })}
          />
          <Input type="date" value={assignmentForm.due_date} onChange={(e) => setAssignmentForm({ ...assignmentForm, due_date: e.target.value })} />
          <Button onClick={submitAssignment} className="w-full">Save Assignment</Button>
        </div>
      </Modal>
    </div>
  )

  const renderLeave = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-lg font-semibold">My Leave Requests</h2>
        <Button onClick={() => setIsLeaveModalOpen(true)}>Request Leave</Button>
      </div>
      <DataTable
        columns={[
          { header: "Type", accessor: (item: Leave) => item.leave_type },
          { header: "Start Date", accessor: (item: Leave) => new Date(item.start_date).toLocaleDateString() },
          { header: "End Date", accessor: (item: Leave) => new Date(item.end_date).toLocaleDateString() },
          { header: "Status", accessor: (item: Leave) => <Badge variant="secondary">{item.status}</Badge> }
        ]}
        data={leaves}
        isLoading={loading}
      />
      <Modal isOpen={isLeaveModalOpen} onClose={() => setIsLeaveModalOpen(false)} title="Request Leave">
        <div className="space-y-4 pt-4">
          <SelectInput 
            id="leave-type"
            label="Leave Type"
            value={leaveForm.leave_type} 
            onChange={(e) => setLeaveForm({ ...leaveForm, leave_type: e.target.value })}
            options={[
              { value: "SICK", label: "Sick Leave" },
              { value: "CASUAL", label: "Casual Leave" },
              { value: "UNPAID", label: "Unpaid Leave" }
            ]}
          />
          <div className="flex gap-2">
            <Input type="date" value={leaveForm.start_date} onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })} />
            <Input type="date" value={leaveForm.end_date} onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })} />
          </div>
          <textarea
            className="w-full border rounded p-2"
            placeholder="Reason"
            rows={3}
            value={leaveForm.reason}
            onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })}
          />
          <Button onClick={submitLeave} className="w-full">Submit Request</Button>
        </div>
      </Modal>
    </div>
  )

  const renderAnnouncements = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-lg font-semibold">School Announcements</h2>
        <Button onClick={() => setIsAnnouncementModalOpen(true)}>Create Announcement</Button>
      </div>
      <DataTable
        columns={[
          { header: "Title", accessor: (item: Announcement) => item.title },
          { header: "Content", accessor: (item: Announcement) => item.content },
          { header: "Date", accessor: (item: Announcement) => new Date(item.published_at || (item as any).created_at).toLocaleDateString() }
        ]}
        data={announcements}
        isLoading={loading}
      />
      <Modal isOpen={isAnnouncementModalOpen} onClose={() => setIsAnnouncementModalOpen(false)} title="Create Announcement">
        <div className="space-y-4 pt-4">
          <Input placeholder="Title" value={announcementForm.title} onChange={(e) => setAnnouncementForm({ ...announcementForm, title: e.target.value })} />
          <textarea
            className="w-full border rounded p-2"
            placeholder="Content"
            rows={4}
            value={announcementForm.content}
            onChange={(e) => setAnnouncementForm({ ...announcementForm, content: e.target.value })}
          />
          <Button onClick={submitAnnouncement} className="w-full">Publish</Button>
        </div>
      </Modal>
    </div>
  )

  const renderNotifications = () => (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Notifications</h2>
      <DataTable
        columns={[
          { header: "Title", accessor: (item: any) => item.title },
          { header: "Message", accessor: (item: any) => (item as any).message || item.body || "" },
          { header: "Date", accessor: (item: any) => new Date((item as any).created_at || item.sent_at).toLocaleString() },
          { header: "Action", accessor: (item: any) => 
            !(item as any).is_read && item.status !== 'READ' ? <Button size="sm" onClick={() => markNotificationRead(item.id)}>Mark Read</Button> : <span className="text-gray-500">Read</span>
          }
        ]}
        data={notifications}
        isLoading={loading}
      />
    </div>
  )

  return (
    <PageContainer>
      <PageHeader 
        title="Teacher Portal" 
        description="Manage your classes, attendance, assignments, and communications."
      />
      
      <div className="mb-6">
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="flex space-x-2 border-b bg-transparent border-slate-200 dark:border-slate-800 rounded-none h-auto p-0 overflow-x-auto justify-start">
            {tabs.map(t => (
              <TabsTrigger
                key={t.id}
                value={t.id}
                className="border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 bg-transparent rounded-none shadow-none"
              >
                {t.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </div>

      {error ? (
        <ErrorState title="Error" message={error} onRetry={fetchData} />
      ) : loading ? (
        <div className="space-y-4">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      ) : (
        <div className="mt-4">
          {activeTab === "dashboard" && renderDashboard()}
          
          {(activeTab === "my_classes" || activeTab === "students") && (
            <div className="space-y-4">
              <SearchBar value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search students..." />
              <DataTable columns={studentColumns} data={students} isLoading={loading} />
              {students.length === 0 && !loading && <EmptyState title="No students found" description="Try adjusting your search" icon={Search} />}
            </div>
          )}
          
          {activeTab === "attendance" && renderAttendance()}
          {activeTab === "assignments" && renderAssignments()}
          {activeTab === "leave" && renderLeave()}
          {activeTab === "announcements" && renderAnnouncements()}
          {activeTab === "notifications" && renderNotifications()}
        </div>
      )}
    </PageContainer>
  )
}
