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
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
} from "../../../components/ui"
import {
  CrudTable,
  CrudDrawer,
  CrudToolbar,
} from "../../../components/crud"
import { communicationApi, Announcement } from "../../../lib/api"
import { Send, FileText, Mail, MessageSquare, AlertTriangle, RefreshCw } from "lucide-react"

interface OutboxItem {
  id: string
  recipient: string
  subject: string
  channel: "SMS" | "Email" | "Push"
  status: "SENT" | "PENDING" | "FAILED"
  date: string
}

const INITIAL_OUTBOX: OutboxItem[] = [
  { id: "msg_1", recipient: "Parents of Grade 10", subject: "Syllabus details for physics", channel: "Email", status: "SENT", date: "2026-07-25 10:15" },
  { id: "msg_2", recipient: "All Transport Route 4", subject: "Delay update", channel: "SMS", status: "FAILED", date: "2026-07-25 11:00" },
  { id: "msg_3", recipient: "All Teachers", subject: "Welfare Committee Meeting", channel: "Push", status: "PENDING", date: "2026-07-25 14:00" },
]

export default function CommunicationCenter() {
  const [activeTab, setActiveTab] = React.useState("announcements")
  const [searchQuery, setSearchQuery] = React.useState("")

  // Mock states
  const [outbox, setOutbox] = React.useState<OutboxItem[]>(INITIAL_OUTBOX)
  const [announcements, setAnnouncements] = React.useState<Announcement[]>([
    { id: "ann_1", title: "Semester Exams Registration Open", content: "All pupils must register before end of next week.", author_id: "Principal office", target_type: "ALL", priority: "HIGH", status: "PUBLISHED" },
    { id: "ann_2", title: "Winter break schedule adjustment", content: "School dates adjusted to match holiday regulations.", author_id: "Admin", target_type: "STUDENTS", priority: "MEDIUM", status: "DRAFT" },
  ])

  // Form states
  const [isComposeOpen, setIsComposeOpen] = React.useState(false)
  const [composeType, setComposeType] = React.useState<"announcement" | "broadcast">("announcement")
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" } | null>(null)

  // Announcement inputs
  const [annTitle, setAnnTitle] = React.useState("")
  const [annContent, setAnnContent] = React.useState("")
  const [annTarget, setAnnTarget] = React.useState("ALL")
  const [annPriority, setAnnPriority] = React.useState("MEDIUM")

  // Broadcast inputs
  const [bRecipient, setBRecipient] = React.useState("")
  const [bSubject, setBSubject] = React.useState("")
  const [bChannel, setBChannel] = React.useState<"SMS" | "Email" | "Push">("Email")
  const [bContent, setBContent] = React.useState("")

  const showToast = (message: string, type: "success" | "error" = "success") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  const handleComposeSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    if (composeType === "announcement") {
      if (!annTitle.trim() || !annContent.trim()) {
        showToast("Please fill all required fields", "error")
        return
      }

      const newAnn: Announcement = {
        id: "ann_" + Math.random().toString(36).substring(2, 9),
        title: annTitle.trim(),
        content: annContent.trim(),
        author_id: "Principal office",
        target_type: annTarget,
        priority: annPriority,
        status: "PUBLISHED",
      }

      setAnnouncements((prev) => [newAnn, ...prev])
      showToast("Announcement published successfully", "success")
    } else {
      if (!bRecipient.trim() || !bSubject.trim() || !bContent.trim()) {
        showToast("Please fill all required fields", "error")
        return
      }

      const newMsg: OutboxItem = {
        id: "msg_" + Math.random().toString(36).substring(2, 9),
        recipient: bRecipient.trim(),
        subject: bSubject.trim(),
        channel: bChannel,
        status: "SENT",
        date: new Date().toISOString().replace("T", " ").substring(0, 16),
      }

      setOutbox((prev) => [newMsg, ...prev])
      showToast("Broadcast message queued for delivery", "success")
    }

    setIsComposeOpen(false)
    resetForms()
  }

  const resetForms = () => {
    setAnnTitle("")
    setAnnContent("")
    setAnnTarget("ALL")
    setAnnPriority("MEDIUM")
    setBRecipient("")
    setBSubject("")
    setBChannel("Email")
    setBContent("")
  }

  const handleRetry = (id: string) => {
    setOutbox((prev) =>
      prev.map((msg) => (msg.id === id ? { ...msg, status: "SENT" } : msg))
    )
    showToast("Message retried and sent successfully", "success")
  }

  const annColumns = [
    {
      header: "Title",
      accessor: (a: Announcement) => <span className="font-semibold text-slate-800 dark:text-slate-200">{a.title}</span>,
    },
    {
      header: "Target Group",
      accessor: (a: Announcement) => <Badge>{a.target_type}</Badge>,
    },
    {
      header: "Priority",
      accessor: (a: Announcement) => (
        <Badge variant={a.priority === "HIGH" ? "destructive" : "secondary"}>
          {a.priority}
        </Badge>
      ),
    },
    {
      header: "Status",
      accessor: (a: Announcement) => (
        <Badge variant={a.status === "PUBLISHED" ? "success" : "warning"}>
          {a.status}
        </Badge>
      ),
    },
  ]

  const outboxColumns = [
    {
      header: "Recipient Group",
      accessor: (o: OutboxItem) => <span className="font-semibold">{o.recipient}</span>,
    },
    {
      header: "Subject Matter",
      accessor: (o: OutboxItem) => <span>{o.subject}</span>,
    },
    {
      header: "Channel",
      accessor: (o: OutboxItem) => <Badge>{o.channel}</Badge>,
    },
    {
      header: "Delivery Status",
      accessor: (o: OutboxItem) => {
        const variants: Record<string, "success" | "warning" | "destructive"> = {
          SENT: "success",
          PENDING: "warning",
          FAILED: "destructive",
        }
        return <Badge variant={variants[o.status]}>{o.status}</Badge>
      },
    },
    {
      header: "Actions",
      accessor: (o: OutboxItem) =>
        o.status === "FAILED" ? (
          <Button size="sm" variant="outline" className="text-indigo-600 flex items-center gap-1" onClick={() => handleRetry(o.id)}>
            <RefreshCw className="h-3 w-3 animate-spin" /> Retry
          </Button>
        ) : (
          <span className="text-slate-400 italic">No actions</span>
        ),
    },
  ]

  const filteredAnnouncements = announcements.filter((a) =>
    a.title.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const filteredOutbox = outbox.filter((o) =>
    o.recipient.toLowerCase().includes(searchQuery.toLowerCase()) ||
    o.subject.toLowerCase().includes(searchQuery.toLowerCase())
  )

  return (
    <PageContainer>
      <PageHeader
        title="Communication & Message Hub"
        description="Configure systemic notifications, publish official circular notices, compose email blasts, and check delivery status logs."
        actions={
          <div className="flex gap-2">
            <Button size="sm" className="bg-indigo-600 text-white" onClick={() => { setComposeType("announcement"); setIsComposeOpen(true); }}>
              <Send className="mr-2 h-4 w-4" /> Compose Notice
            </Button>
            <Button size="sm" variant="outline" onClick={() => { setComposeType("broadcast"); setIsComposeOpen(true); }}>
              <Mail className="mr-2 h-4 w-4" /> Send Broadcast
            </Button>
          </div>
        }
      />

      <div className="p-3 bg-amber-50 dark:bg-amber-950/20 text-amber-800 dark:text-amber-300 border border-amber-100 dark:border-amber-900/50 rounded-lg flex items-center gap-2 text-xs mb-6">
        <AlertTriangle className="h-4 w-4 flex-shrink-0" />
        <div>
          <strong>Live communication link:</strong> Local notifications queues verify SMS/Email integration channels. (Requires Live Backend API)
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList>
          <TabsTrigger value="announcements">Official Announcements & Circulars</TabsTrigger>
          <TabsTrigger value="outbox">Broadcast Delivery Status Logs</TabsTrigger>
        </TabsList>

        <TabsContent value="announcements" className="space-y-6">
          <CrudToolbar
            onSearch={setSearchQuery}
            searchPlaceholder="Search announcements..."
            canCreate={false}
          />
          <CrudTable
            columns={annColumns}
            data={filteredAnnouncements}
            isLoading={false}
            entityName="announcements"
          />
        </TabsContent>

        <TabsContent value="outbox" className="space-y-6">
          <CrudToolbar
            onSearch={setSearchQuery}
            searchPlaceholder="Search delivery outbox..."
            canCreate={false}
          />
          <CrudTable
            columns={outboxColumns}
            data={filteredOutbox}
            isLoading={false}
            entityName="broadcast deliveries"
          />
        </TabsContent>
      </Tabs>

      {/* Compose Drawer */}
      <CrudDrawer
        isOpen={isComposeOpen}
        onClose={() => {
          if ((annTitle || bSubject) && !confirm("Discard message draft?")) return
          setIsComposeOpen(false)
          resetForms()
        }}
        title={composeType === "announcement" ? "Compose Official Notice" : "Send Outbound Broadcast"}
        onSubmit={handleComposeSubmit}
      >
        {composeType === "announcement" ? (
          <>
            <div className="space-y-1.5">
              <label className="block text-xs font-medium">Notice Title *</label>
              <Input value={annTitle} onChange={(e) => setAnnTitle(e.target.value)} placeholder="e.g. Midterm Physics Practical Schedule" autoFocus />
            </div>

            <SelectInput
              id="ann-target"
              label="Target Group"
              value={annTarget}
              onChange={(e) => setAnnTarget(e.target.value)}
              options={[
                { value: "ALL", label: "All Users" },
                { value: "STUDENTS", label: "Students" },
                { value: "TEACHERS", label: "Teachers" },
                { value: "PARENTS", label: "Parents" },
              ]}
            />

            <SelectInput
              id="ann-priority"
              label="Priority Level"
              value={annPriority}
              onChange={(e) => setAnnPriority(e.target.value)}
              options={[
                { value: "HIGH", label: "High" },
                { value: "MEDIUM", label: "Medium" },
                { value: "LOW", label: "Low" },
              ]}
            />

            <div className="space-y-1.5">
              <label className="block text-xs font-medium">Message Body *</label>
              <textarea
                className="w-full min-h-[120px] p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-transparent text-xs text-slate-800 focus:outline-none"
                value={annContent}
                onChange={(e) => setAnnContent(e.target.value)}
                placeholder="Write official announcement details..."
              />
            </div>
          </>
        ) : (
          <>
            <div className="space-y-1.5">
              <label className="block text-xs font-medium">Recipient Description *</label>
              <Input value={bRecipient} onChange={(e) => setBRecipient(e.target.value)} placeholder="e.g. Parents of Grade 10" autoFocus />
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium">Message Subject *</label>
              <Input value={bSubject} onChange={(e) => setBSubject(e.target.value)} placeholder="e.g. Delayed Bus schedule update" />
            </div>

            <SelectInput
              id="b-channel"
              label="Broadcast Channel"
              value={bChannel}
              onChange={(e) => setBChannel(e.target.value as "SMS" | "Email" | "Push")}
              options={[
                { value: "Email", label: "Email Dispatch" },
                { value: "SMS", label: "SMS Gateway" },
                { value: "Push", label: "In-App Push Alert" },
              ]}
            />

            <div className="space-y-1.5">
              <label className="block text-xs font-medium">Content *</label>
              <textarea
                className="w-full min-h-[100px] p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-transparent text-xs text-slate-800 focus:outline-none"
                value={bContent}
                onChange={(e) => setBContent(e.target.value)}
                placeholder="Write dispatch message body..."
              />
            </div>
          </>
        )}
      </CrudDrawer>

      {toast && (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      )}
    </PageContainer>
  )
}
