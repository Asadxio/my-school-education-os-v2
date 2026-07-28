"use client"

import React, { useState, useEffect, useCallback } from "react"
import { useAuth } from "@/context/AuthContext"
import { enterpriseFetch } from "@/lib/api-client"
import {
  PageContainer,
  PageHeader,
  Tabs,
  TabsList,
  TabsTrigger,
  Badge,
  Skeleton,
  ErrorState,
  EmptyState,
  KPICard,
  DataTable,
  SearchBar,
  Button,
  Card,
  Avatar
} from "@/components/ui"
import {
  Calendar,
  CreditCard,
  BookOpen,
  Bell,
  MessageSquare,
  FileText,
  User,
  CheckCircle,
  Clock,
  AlertCircle
} from "lucide-react"

// Types
interface Student {
  id: string
  first_name: string
  last_name: string
  roll_number?: string
  grade?: string
  section?: string
  status?: string
  profile_picture?: string
}

interface AttendanceRecord {
  id: string
  date: string
  status: "PRESENT" | "ABSENT" | "LATE" | "EXCUSED"
  remarks?: string
  subject?: string
}

interface Invoice {
  id: string
  invoice_number?: string
  fee_name: string
  total_amount: number
  due_date: string
  status: "PAID" | "PENDING" | "OVERDUE" | "DRAFT"
}

interface Assignment {
  id: string
  title: string
  description: string
  due_date: string
  status: string
  course_name?: string
}

interface Notification {
  id: string
  title: string
  message: string
  is_read: boolean
  created_at: string
}

interface Conversation {
  id: string
  participants: any[]
  last_message?: { content: string }
  updated_at: string
}

interface Announcement {
  id: string
  title: string
  content: string
  published_at: string
}

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "attendance", label: "Attendance" },
  { id: "fees", label: "Fees" },
  { id: "homework", label: "Homework" },
  { id: "notifications", label: "Notifications" },
  { id: "messages", label: "Messages" },
  { id: "circulars", label: "Circulars" },
  { id: "profile", label: "Profile" },
]

const attendanceVariant = {
  PRESENT: "success",
  ABSENT: "destructive",
  LATE: "warning",
  EXCUSED: "secondary",
} as const

const invoiceVariant = {
  PAID: "success",
  PENDING: "warning",
  OVERDUE: "destructive",
  DRAFT: "secondary",
} as const

export default function ParentPortal() {
  const { user } = useAuth()
  const [activeTab, setActiveTab] = useState("overview")
  const [student, setStudent] = useState<Student | null>(null)
  const [studentLoading, setStudentLoading] = useState(false)
  const [studentError, setStudentError] = useState<string | null>(null)

  const fetchLinkedStudent = useCallback(async () => {
    try {
      setStudentLoading(true)
      setStudentError(null)
      // Assuming search endpoint returns the first linked student for this parent
      const res = await enterpriseFetch<any>("/api/v1/students/search?limit=1")
      if (!res.success) throw new Error( "Failed to fetch linked student")
      const data = res.data
      if (data?.items?.length > 0) {
        setStudent(data.items[0])
      } else if (Array.isArray(data) && data.length > 0) {
        setStudent(data[0])
      } else {
        setStudentError("No linked student profile found.")
      }
    } catch (err: any) {
      setStudentError(err.message || "Failed to fetch student")
    } finally {
      setStudentLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchLinkedStudent()
  }, [fetchLinkedStudent])

  return (
    <PageContainer>
      <PageHeader
        title="Parent Portal"
        description={student ? `Viewing portal for ${student.first_name} ${student.last_name}` : "Stay connected with your child's school life"}
      />
      <div className="mt-6 mb-6">
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="flex space-x-2 border-b bg-transparent border-slate-200 dark:border-slate-800 rounded-none h-auto p-0 overflow-x-auto justify-start">
            {TABS.map(t => (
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

      <div className="mt-6">
        {studentLoading && <Skeleton className="h-96 w-full" />}
        {studentError && !studentLoading && <ErrorState title="Error Loading Profile" message={studentError} onRetry={fetchLinkedStudent} />}
        {!studentLoading && !studentError && !student && (
          <EmptyState title="No Student Linked" description="Please contact school administration to link your child's profile." icon={User} />
        )}
        
        {!studentLoading && !studentError && student && (
          <div className="space-y-6">
            {activeTab === "overview" && <OverviewTab student={student} user={user} />}
            {activeTab === "attendance" && <AttendanceTab student={student} />}
            {activeTab === "fees" && <FeesTab student={student} />}
            {activeTab === "homework" && <HomeworkTab student={student} />}
            {activeTab === "notifications" && <NotificationsTab user={user} />}
            {activeTab === "messages" && <MessagesTab user={user} />}
            {activeTab === "circulars" && <CircularsTab />}
            {activeTab === "profile" && <ProfileTab student={student} />}
          </div>
        )}
      </div>
    </PageContainer>
  )
}

function OverviewTab({ student, user }: { student: Student, user: any }) {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const userId = user?.id || "default"
      const res = await enterpriseFetch<any>(`/api/v1/communication/portals/parent/${userId}?campus_id=default_campus`)
      if (!res.success) throw new Error( "Failed to load portal feed")
      const result = res.data
      setData(result)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [user])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  if (loading) return <Skeleton className="h-64 w-full" />
  if (error) return <ErrorState title="Failed to load overview" message={error} onRetry={fetchData} />

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard title="Attendance" value={`${data?.attendance_percentage || 0}%`} description="This month" trend={{ value: "+0%", isPositive: true }} icon={<Calendar className="h-5 w-5" />} />
        <KPICard title="Pending Fees" value={`$${data?.pending_fees || 0}`} description="Due soon" trend={{ value: "-0%", isPositive: false }} icon={<CreditCard className="h-5 w-5" />} />
        <KPICard title="Upcoming Exams" value={`${data?.upcoming_exams_count || 0}`} description="Next 30 days" icon={<BookOpen className="h-5 w-5" />} />
        <KPICard title="Unread Notifications" value={`${data?.unread_notifications || 0}`} description="Action required" icon={<Bell className="h-5 w-5" />} />
      </div>
      <Card className="p-6">
        <h3 className="text-lg font-medium mb-4">Recent Activity</h3>
        {data?.recent_activity?.length > 0 ? (
          <ul className="space-y-4">
            {data.recent_activity.map((act: any, i: number) => (
              <li key={i} className="flex items-start space-x-3">
                <div className="bg-indigo-100 p-2 rounded-full text-indigo-600">
                  <CheckCircle className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-medium">{act.description}</p>
                  <p className="text-xs text-gray-500">{new Date(act.timestamp).toLocaleString()}</p>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState title="No recent activity" description="No updates to show right now" />
        )}
      </Card>
    </div>
  )
}

function AttendanceTab({ student }: { student: Student }) {
  const [records, setRecords] = useState<AttendanceRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [skip, setSkip] = useState(0)
  const limit = 20

  const fetchAttendance = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>(`/api/v1/attendance/records?person_id=${student.id}&person_type=STUDENT&limit=${limit}&skip=${skip}`)
      if (!res.success) throw new Error( "Failed to load attendance")
      const data = res.data
      setRecords(data.items || data || [])
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [student.id, skip])

  useEffect(() => {
    fetchAttendance()
  }, [fetchAttendance])

  const columns = [
    { header: "Date", accessor: (item: AttendanceRecord) => new Date(item.date).toLocaleDateString() },
    { header: "Subject/Class", accessor: (item: AttendanceRecord) => item.subject || "N/A" },
    { header: "Status", accessor: (item: AttendanceRecord) => (
      <Badge variant={attendanceVariant[item.status as keyof typeof attendanceVariant] || "secondary"}>{item.status}</Badge>
    )},
    { header: "Remarks", accessor: (item: AttendanceRecord) => item.remarks || "N/A" },
  ]

  if (error) return <ErrorState title="Failed to load attendance" message={error} onRetry={fetchAttendance} />

  return (
    <Card className="p-4">
      <DataTable
        columns={columns}
        data={records}
        isLoading={loading}
      />
      <div className="flex justify-between items-center mt-4">
        <Button variant="outline" onClick={() => setSkip(Math.max(0, skip - limit))} disabled={skip === 0 || loading}>Previous</Button>
        <span className="text-sm text-gray-500">Showing {skip + 1} to {skip + records.length}</span>
        <Button variant="outline" onClick={() => setSkip(skip + limit)} disabled={records.length < limit || loading}>Next</Button>
      </div>
    </Card>
  )
}

function FeesTab({ student }: { student: Student }) {
  const [invoices, setInvoices] = useState<Invoice[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [statusFilter, setStatusFilter] = useState("")

  const fetchFees = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>(`/finance/v2/ar/invoices?debtor_id=${student.id}${statusFilter ? `&status=${statusFilter}` : ""}`)
      if (!res.success) throw new Error( "Failed to load invoices")
      const data = res.data
      setInvoices(data.items || data || [])
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [student.id, statusFilter])

  useEffect(() => {
    fetchFees()
  }, [fetchFees])

  const columns = [
    { header: "Fee Description", accessor: (item: Invoice) => item.fee_name },
    { header: "Amount", accessor: (item: Invoice) => `$${item.total_amount?.toFixed(2)}` },
    { header: "Due Date", accessor: (item: Invoice) => new Date(item.due_date).toLocaleDateString() },
    { header: "Status", accessor: (item: Invoice) => (
      <Badge variant={invoiceVariant[item.status as keyof typeof invoiceVariant] || "secondary"}>{item.status}</Badge>
    )},
    { header: "Action", accessor: (item: Invoice) => (
      item.status !== "PAID" ? <Button size="sm">Pay Now</Button> : <span className="text-gray-400">Settled</span>
    )},
  ]

  return (
    <Card className="p-4">
      <div className="flex gap-4 mb-4">
        <select 
          className="border border-slate-300 dark:border-slate-700 rounded-md p-2 bg-white dark:bg-slate-900"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">All Statuses</option>
          <option value="PENDING">Pending</option>
          <option value="PAID">Paid</option>
          <option value="OVERDUE">Overdue</option>
        </select>
      </div>
      {error ? (
        <ErrorState title="Error" message={error} onRetry={fetchFees} />
      ) : (
        <DataTable columns={columns} data={invoices} isLoading={loading} />
      )}
    </Card>
  )
}

function HomeworkTab({ student }: { student: Student }) {
  const [assignments, setAssignments] = useState<Assignment[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchHomework = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>("/lms/assignments")
      if (!res.success) throw new Error( "Failed to load homework")
      const data = res.data
      setAssignments(data.items || data || [])
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchHomework()
  }, [fetchHomework])

  const columns = [
    { header: "Subject", accessor: (item: Assignment) => item.course_name || "N/A" },
    { header: "Title", accessor: (item: Assignment) => item.title },
    { header: "Due Date", accessor: (item: Assignment) => new Date(item.due_date).toLocaleDateString() },
    { header: "Status", accessor: (item: Assignment) => (
      <Badge variant={item.status === "COMPLETED" ? "success" : "warning"}>{item.status || "PENDING"}</Badge>
    )},
  ]

  if (error) return <ErrorState title="Error loading assignments" message={error} onRetry={fetchHomework} />

  return (
    <Card className="p-4">
      <DataTable columns={columns} data={assignments} isLoading={loading} />
    </Card>
  )
}

function NotificationsTab({ user }: { user: any }) {
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchNotifications = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const userId = user?.id || "default"
      const res = await enterpriseFetch<any>(`/api/v1/communication/notifications/${userId}`)
      if (!res.success) throw new Error( "Failed to load notifications")
      const data = res.data
      setNotifications(data.items || data || [])
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [user])

  useEffect(() => {
    fetchNotifications()
  }, [fetchNotifications])

  const markAsRead = async (id: string) => {
    try {
      await enterpriseFetch(`/api/v1/communication/notifications/${id}/read`, { method: "PATCH" })
      setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n))
    } catch (err) {
      console.error(err)
    }
  }

  if (loading) return <Skeleton className="h-64 w-full" />
  if (error) return <ErrorState title="Error" message={error} onRetry={fetchNotifications} />
  if (notifications.length === 0) return <EmptyState title="No Notifications" description="You're all caught up!" icon={Bell} />

  return (
    <div className="space-y-4">
      {notifications.map(notif => (
        <Card key={notif.id} className={`p-4 flex justify-between items-start ${notif.is_read ? 'opacity-70' : 'border-l-4 border-indigo-500'}`}>
          <div>
            <h4 className="font-semibold text-lg">{notif.title}</h4>
            <p className="text-gray-600 dark:text-gray-300 mt-1">{notif.message}</p>
            <p className="text-xs text-gray-400 mt-2">{new Date(notif.created_at).toLocaleString()}</p>
          </div>
          {!notif.is_read && (
            <Button size="sm" variant="outline" onClick={() => markAsRead(notif.id)}>Mark Read</Button>
          )}
        </Card>
      ))}
    </div>
  )
}

function MessagesTab({ user }: { user: any }) {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchConversations = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const userId = user?.id || "default"
      const res = await enterpriseFetch<any>(`/api/v1/communication/messages/conversations/${userId}`)
      if (!res.success) throw new Error( "Failed to load messages")
      const data = res.data
      setConversations(data.items || data || [])
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [user])

  useEffect(() => {
    fetchConversations()
  }, [fetchConversations])

  if (loading) return <Skeleton className="h-64 w-full" />
  if (error) return <ErrorState title="Error" message={error} onRetry={fetchConversations} />
  if (conversations.length === 0) return <EmptyState title="No Messages" description="You have no active conversations." icon={MessageSquare} />

  return (
    <div className="space-y-4">
      {conversations.map(conv => (
        <Card key={conv.id} className="p-4 hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer transition-colors">
          <div className="flex items-center space-x-4">
            <Avatar className="h-10 w-10 bg-indigo-100 text-indigo-700">T</Avatar>
            <div className="flex-1">
              <h4 className="font-semibold">{conv.participants?.map(p => p.name).join(", ") || "Unknown Teacher"}</h4>
              <p className="text-sm text-gray-500 truncate">{conv.last_message?.content || "No recent messages"}</p>
            </div>
            <span className="text-xs text-gray-400">{new Date(conv.updated_at).toLocaleDateString()}</span>
          </div>
        </Card>
      ))}
    </div>
  )
}

function CircularsTab() {
  const [circulars, setCirculars] = useState<Announcement[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchCirculars = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>("/api/v1/communication/announcements?campus_id=default_campus")
      if (!res.success) throw new Error( "Failed to load circulars")
      const data = res.data
      setCirculars(data.items || data || [])
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchCirculars()
  }, [fetchCirculars])

  if (loading) return <Skeleton className="h-64 w-full" />
  if (error) return <ErrorState title="Error" message={error} onRetry={fetchCirculars} />
  if (circulars.length === 0) return <EmptyState title="No Circulars" description="No announcements available at this time." icon={FileText} />

  return (
    <div className="space-y-4">
      {circulars.map(circ => (
        <Card key={circ.id} className="p-5">
          <div className="flex justify-between items-start mb-2">
            <h3 className="text-xl font-bold">{circ.title}</h3>
            <span className="text-sm text-gray-500 flex items-center"><Clock className="h-4 w-4 mr-1" /> {new Date(circ.published_at).toLocaleDateString()}</span>
          </div>
          <p className="text-gray-700 dark:text-gray-300 whitespace-pre-line">{circ.content}</p>
        </Card>
      ))}
    </div>
  )
}

function ProfileTab({ student }: { student: Student }) {
  return (
    <Card className="p-8">
      <div className="flex flex-col md:flex-row items-center md:items-start space-y-6 md:space-y-0 md:space-x-8">
        <Avatar className="h-32 w-32 text-4xl">{student.first_name.charAt(0)}{student.last_name.charAt(0)}</Avatar>
        <div className="flex-1 space-y-4">
          <div>
            <h2 className="text-3xl font-bold">{student.first_name} {student.last_name}</h2>
            <Badge variant="success" className="mt-2">{student.status || "ACTIVE"}</Badge>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-4 border-t border-slate-200 dark:border-slate-700">
            <div>
              <p className="text-sm text-gray-500">Student ID</p>
              <p className="font-semibold">{student.id}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Roll Number</p>
              <p className="font-semibold">{student.roll_number || "N/A"}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Grade</p>
              <p className="font-semibold">{student.grade || "N/A"}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Section</p>
              <p className="font-semibold">{student.section || "N/A"}</p>
            </div>
          </div>
        </div>
      </div>
    </Card>
  )
}
