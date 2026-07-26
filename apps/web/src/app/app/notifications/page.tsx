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
  CrudTable,
  CrudDrawer,
  CrudToolbar,
} from "../../../components/crud"
import { useNotifications, useMarkNotificationRead } from "../../../hooks/useNotifications"
import { Bell, Eye, Trash2, MailOpen, AlertTriangle } from "lucide-react"

type NotificationCategory = "Academic" | "Finance" | "Transport" | "Hostel" | "Administration" | "System"

export default function NotificationsCenter() {
  const [statusFilter, setStatusFilter] = React.useState<string>("ALL")
  const [priorityFilter, setPriorityFilter] = React.useState<string>("ALL")
  const [categoryFilter, setCategoryFilter] = React.useState<string>("ALL")
  const [searchQuery, setSearchQuery] = React.useState("")

  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" } | null>(null)
  const [selectedNotif, setSelectedNotif] = React.useState<any>(null)

  // Query Hook
  const { data: notifications = [], isLoading, refetch } = useNotifications("user_101", statusFilter === "ALL" ? undefined : statusFilter)
  const markReadMutation = useMarkNotificationRead()

  const showToast = (message: string, type: "success" | "error" = "success") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  // Soft delete locally simulated
  const [localNotifications, setLocalNotifications] = React.useState<any[]>([])

  React.useEffect(() => {
    if (notifications.length > 0) {
      setLocalNotifications(notifications)
    }
  }, [notifications])

  const handleMarkRead = async (id: string) => {
    try {
      await markReadMutation.mutateAsync(id)
      setLocalNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, status: "READ" } : n))
      )
      showToast("Notification marked as read", "success")
    } catch (e) {
      showToast("Failed to mark as read", "error")
    }
  }

  const handleMarkAllRead = () => {
    setLocalNotifications((prev) => prev.map((n) => ({ ...n, status: "READ" })))
    showToast("All notifications marked as read", "success")
  }

  const handleDelete = (id: string) => {
    setLocalNotifications((prev) => prev.filter((n) => n.id !== id))
    showToast("Notification deleted", "success")
    if (selectedNotif?.id === id) {
      setSelectedNotif(null)
    }
  }

  const filtered = localNotifications.filter((n) => {
    const matchesSearch = n.title.toLowerCase().includes(searchQuery.toLowerCase()) || n.body.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesPriority = priorityFilter === "ALL" || n.priority === priorityFilter
    const matchesCategory = categoryFilter === "ALL" || n.category === categoryFilter
    return matchesSearch && matchesPriority && matchesCategory
  })

  const getPriorityBadge = (p: string) => {
    const variants: Record<string, "destructive" | "warning" | "secondary"> = {
      HIGH: "destructive",
      MEDIUM: "warning",
      LOW: "secondary",
    }
    return <Badge variant={variants[p] || "secondary"}>{p}</Badge>
  }

  const columns = [
    {
      header: "Category",
      accessor: (n: any) => <Badge>{n.category}</Badge>,
    },
    {
      header: "Title",
      accessor: (n: any) => (
        <span className={`font-semibold ${n.status === "QUEUED" ? "text-slate-900 dark:text-slate-100" : "text-slate-400"}`}>
          {n.title}
        </span>
      ),
    },
    {
      header: "Priority",
      accessor: (n: any) => getPriorityBadge(n.priority),
    },
    {
      header: "Status",
      accessor: (n: any) => (
        <Badge variant={n.status === "QUEUED" ? "warning" : "success"}>
          {n.status === "QUEUED" ? "Unread" : "Read"}
        </Badge>
      ),
    },
    {
      header: "Actions",
      accessor: (n: any) => (
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => setSelectedNotif(n)}>
            <Eye className="h-3.5 w-3.5" />
          </Button>
          {n.status === "QUEUED" && (
            <Button size="sm" variant="outline" className="text-indigo-600 hover:text-indigo-700" onClick={() => handleMarkRead(n.id)}>
              <MailOpen className="h-3.5 w-3.5" />
            </Button>
          )}
          <Button size="sm" variant="outline" className="text-red-600 hover:text-red-700" onClick={() => handleDelete(n.id)}>
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      ),
    },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Notifications Center"
        description="View and action real-time broadcasts, systemic alerts, and automated policy changes."
        actions={
          <Button size="sm" className="bg-indigo-600 text-white" onClick={handleMarkAllRead}>
            Mark All as Read
          </Button>
        }
      />

      <div className="p-3 bg-amber-50 dark:bg-amber-950/20 text-amber-800 dark:text-amber-300 border border-amber-100 dark:border-amber-900/50 rounded-lg flex items-center gap-2 text-xs mb-6">
        <AlertTriangle className="h-4 w-4 flex-shrink-0" />
        <div>
          <strong>Live sync notification:</strong> Under offline sandbox contexts, real-time alert streams are classified as <code>&ldquo;Requires Live Notification API&rdquo;</code>.
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-4">
        {/* Filters sidebar */}
        <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 h-fit">
          <CardHeader>
            <CardTitle className="text-sm font-bold">Search & Filters</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-400">Search Text</label>
              <Input placeholder="Search notices..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} />
            </div>

            <SelectInput
              id="category-filter"
              label="Category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              options={[
                { value: "ALL", label: "All Categories" },
                { value: "Academic", label: "Academic" },
                { value: "Finance", label: "Finance" },
                { value: "Transport", label: "Transport" },
                { value: "Hostel", label: "Hostel" },
                { value: "Administration", label: "Administration" },
              ]}
            />

            <SelectInput
              id="priority-filter"
              label="Priority"
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              options={[
                { value: "ALL", label: "All Priorities" },
                { value: "HIGH", label: "High" },
                { value: "MEDIUM", label: "Medium" },
                { value: "LOW", label: "Low" },
              ]}
            />
          </CardContent>
        </Card>

        {/* Notifications list */}
        <div className="md:col-span-3 space-y-6">
          <CrudTable
            columns={columns}
            data={filtered}
            isLoading={isLoading}
            entityName="notifications"
          />
        </div>
      </div>

      {/* Notification Detail Drawer */}
      <CrudDrawer
        isOpen={selectedNotif !== null}
        onClose={() => setSelectedNotif(null)}
        title="Notification Details"
        onSubmit={(e) => {
          e.preventDefault()
          if (selectedNotif) {
            handleMarkRead(selectedNotif.id)
            setSelectedNotif(null)
          }
        }}
      >
        {selectedNotif && (
          <div className="space-y-4 text-xs">
            <div className="flex justify-between items-center">
              <Badge>{selectedNotif.category}</Badge>
              {getPriorityBadge(selectedNotif.priority)}
            </div>
            <div>
              <h3 className="font-bold text-slate-900 dark:text-slate-100 text-sm">{selectedNotif.title}</h3>
              <p className="text-slate-400 mt-0.5">Sent: {new Date(selectedNotif.sent_at).toLocaleString()}</p>
            </div>
            <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg text-slate-700 dark:text-slate-300">
              {selectedNotif.body}
            </div>

            {selectedNotif.status === "QUEUED" && (
              <Button type="submit" className="w-full bg-indigo-600 text-white hover:bg-indigo-700">
                Mark as Read
              </Button>
            )}
          </div>
        )}
      </CrudDrawer>

      {toast && (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      )}
    </PageContainer>
  )
}
