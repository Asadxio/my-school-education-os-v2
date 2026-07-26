"use client"

import * as React from "react"
import { PageContainer } from "../../../components/ui/PageContainer"
import { PageHeader } from "../../../components/ui/PageHeader"
import { KPICard } from "../../../components/ui/KPICard"
import { Card, CardHeader, CardContent } from "../../../components/ui/Card"
import { Button } from "../../../components/ui/Button"
import { Badge } from "../../../components/ui/Badge"
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../../../components/ui/Tabs"
import { Input } from "../../../components/ui/Input"
import { Modal } from "../../../components/ui/Modal"
import {
  Calendar as CalendarIcon,
  CheckCircle2,
  XCircle,
  Clock,
  UserCheck,
  AlertTriangle,
  Plus,
  Send,
  Lock,
  Check,
  X,
} from "lucide-react"

interface AttendanceRecord {
  id: string
  person_id: string
  person_type: "STUDENT" | "EMPLOYEE"
  date: string
  status: "PRESENT" | "ABSENT" | "LATE" | "HALF_DAY" | "EXCUSED" | "LEAVE"
  attendance_type: string
  remarks?: string
  arrival_time?: string
  departure_time?: string
}

interface CorrectionRequest {
  id: string
  attendance_record_id: string
  old_status: string
  new_status: string
  reason: string
  status: "PENDING" | "APPROVED" | "REJECTED"
  approved_by?: string
  approved_at?: string
}

interface LeaveRequest {
  id: string
  person_id: string
  person_type: string
  start_date: string
  end_date: string
  status: "DRAFT" | "SUBMITTED" | "APPROVED" | "REJECTED" | "CANCELLED"
  reason?: string
  approved_by?: string
}

export default function AttendanceDashboardPage() {
  const [activeTab, setActiveTab] = React.useState("marking")
  const [selectedDate, setSelectedDate] = React.useState(new Date().toISOString().split("T")[0])
  const [personType, setPersonType] = React.useState<"STUDENT" | "EMPLOYEE">("STUDENT")

  // Records state
  const [records, setRecords] = React.useState<AttendanceRecord[]>([
    {
      id: "rec-101",
      person_id: "STU-9001",
      person_type: "STUDENT",
      date: selectedDate,
      status: "PRESENT",
      attendance_type: "DAILY",
      arrival_time: "08:00",
    },
    {
      id: "rec-102",
      person_id: "STU-9002",
      person_type: "STUDENT",
      date: selectedDate,
      status: "ABSENT",
      attendance_type: "DAILY",
      remarks: "Unexcused absence",
    },
    {
      id: "rec-103",
      person_id: "STU-9003",
      person_type: "STUDENT",
      date: selectedDate,
      status: "LATE",
      attendance_type: "DAILY",
      arrival_time: "08:35",
      remarks: "Bus delay",
    },
  ])

  // Corrections State
  const [corrections, setCorrections] = React.useState<CorrectionRequest[]>([
    {
      id: "corr-1",
      attendance_record_id: "rec-102",
      old_status: "ABSENT",
      new_status: "EXCUSED",
      reason: "Medical note submitted by parent",
      status: "PENDING",
    },
  ])

  // Leave Requests State
  const [leaves, setLeaves] = React.useState<LeaveRequest[]>([
    {
      id: "leave-1",
      person_id: "EMP-401",
      person_type: "EMPLOYEE",
      start_date: "2026-10-20",
      end_date: "2026-10-22",
      status: "SUBMITTED",
      reason: "Annual Medical Checkup",
    },
  ])

  // Modal / Drawer visibility
  const [isCorrectionModalOpen, setIsCorrectionModalOpen] = React.useState(false)
  const [isLeaveModalOpen, setIsLeaveModalOpen] = React.useState(false)
  const [selectedRecordForCorrection, setSelectedRecordForCorrection] = React.useState<AttendanceRecord | null>(null)

  // Form inputs
  const [correctionReason, setCorrectionReason] = React.useState("")
  const [correctionNewStatus, setCorrectionNewStatus] = React.useState<string>("PRESENT")
  
  const [leavePersonId, setLeavePersonId] = React.useState("")
  const [leaveStartDate, setLeaveStartDate] = React.useState("")
  const [leaveEndDate, setLeaveEndDate] = React.useState("")
  const [leaveReason, setLeaveReason] = React.useState("")

  // Quick stats calculation
  const totalPresent = records.filter((r) => r.status === "PRESENT").length
  const totalAbsent = records.filter((r) => r.status === "ABSENT").length
  const totalLate = records.filter((r) => r.status === "LATE").length
  const attendanceRate = records.length > 0 ? Math.round((totalPresent / records.length) * 100) : 0

  const isLocked = (recDate: string) => {
    const recordDate = new Date(recDate).getTime()
    const now = new Date().getTime()
    const hoursDiff = (now - recordDate) / (1000 * 3600)
    return hoursDiff > 48
  }

  // Handle Mark Single Status
  const handleMarkStatus = (recordId: string, status: "PRESENT" | "ABSENT" | "LATE" | "LEAVE") => {
    setRecords((prev) =>
      prev.map((r) => (r.id === recordId ? { ...r, status } : r))
    )
  }

  // Submit Correction Request
  const handleCorrectionSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedRecordForCorrection) return

    const newCorr: CorrectionRequest = {
      id: `corr-${Date.now()}`,
      attendance_record_id: selectedRecordForCorrection.id,
      old_status: selectedRecordForCorrection.status,
      new_status: correctionNewStatus,
      reason: correctionReason,
      status: "PENDING",
    }
    setCorrections((prev) => [newCorr, ...prev])
    setIsCorrectionModalOpen(false)
    setCorrectionReason("")
  }

  // Approve / Reject Correction
  const handleApproveCorrection = (id: string) => {
    setCorrections((prev) =>
      prev.map((c) => {
        if (c.id === id) {
          // Update referenced record
          setRecords((rPrev) =>
            rPrev.map((rec) =>
              rec.id === c.attendance_record_id
                ? { ...rec, status: c.new_status as any, remarks: `Corrected: ${c.reason}` }
                : rec
            )
          )
          return { ...c, status: "APPROVED", approved_by: "Admin", approved_at: new Date().toISOString() }
        }
        return c
      })
    )
  }

  const handleRejectCorrection = (id: string) => {
    setCorrections((prev) =>
      prev.map((c) => (c.id === id ? { ...c, status: "REJECTED", approved_by: "Admin" } : c))
    )
  }

  // Submit Leave Request
  const handleLeaveSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const newLeave: LeaveRequest = {
      id: `leave-${Date.now()}`,
      person_id: leavePersonId,
      person_type: personType,
      start_date: leaveStartDate,
      end_date: leaveEndDate,
      status: "SUBMITTED",
      reason: leaveReason,
    }
    setLeaves((prev) => [newLeave, ...prev])
    setIsLeaveModalOpen(false)
    setLeavePersonId("")
    setLeaveReason("")
  }

  // Approve Leave Request
  const handleApproveLeave = (leaveId: string) => {
    setLeaves((prev) =>
      prev.map((l) => {
        if (l.id === leaveId) {
          return { ...l, status: "APPROVED", approved_by: "Principal" }
        }
        return l
      })
    )
  }

  return (
    <PageContainer>
      <PageHeader
        title="Attendance & Leave Operations Engine"
        description="Real-time attendance tracking, 48h locks, leave workflow propagation, and correction management."
        actions={
          <div className="flex gap-2">
            <Button size="sm" onClick={() => setIsLeaveModalOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              <Plus className="mr-2 h-4 w-4" />
              Apply Leave
            </Button>
          </div>
        }
      />

      {/* Analytics KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <KPICard
          title="Attendance Rate"
          value={`${attendanceRate}%`}
          description="Overall daily turnout"
          icon={<UserCheck className="h-5 w-5 text-emerald-500" />}
          trend={{ value: "+2.1%", isPositive: true }}
        />
        <KPICard
          title="Present"
          value={totalPresent.toString()}
          description="Marked on time"
          icon={<CheckCircle2 className="h-5 w-5 text-emerald-600" />}
        />
        <KPICard
          title="Absent"
          value={totalAbsent.toString()}
          description="Unexcused / Missing"
          icon={<XCircle className="h-5 w-5 text-rose-600" />}
        />
        <KPICard
          title="Late"
          value={totalLate.toString()}
          description="Delayed arrivals"
          icon={<Clock className="h-5 w-5 text-amber-500" />}
        />
        <KPICard
          title="Pending Approvals"
          value={(corrections.filter((c) => c.status === "PENDING").length + leaves.filter((l) => l.status === "SUBMITTED").length).toString()}
          description="Corrections & Leaves"
          icon={<AlertTriangle className="h-5 w-5 text-indigo-500" />}
        />
      </div>

      {/* Main Tabs Navigation */}
      <Card className="mt-6 border-slate-200 dark:border-slate-800">
        <CardHeader className="border-b border-slate-100 dark:border-slate-800 pb-2">
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList>
              <TabsTrigger value="marking">Attendance Matrix</TabsTrigger>
              <TabsTrigger value="corrections">
                Correction Requests ({corrections.filter((c) => c.status === "PENDING").length})
              </TabsTrigger>
              <TabsTrigger value="leaves">
                Leave Approvals ({leaves.filter((l) => l.status === "SUBMITTED").length})
              </TabsTrigger>
            </TabsList>

            <TabsContent value="marking" className="pt-4">
              <div className="space-y-4">
                {/* Matrix Controls */}
                <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200/60 dark:border-slate-700/60">
                  <div className="flex flex-wrap items-center gap-3">
                    <div>
                      <label className="block text-xs font-semibold text-slate-500 dark:text-slate-400 mb-1">Target Date</label>
                      <Input
                        type="date"
                        value={selectedDate}
                        onChange={(e) => setSelectedDate(e.target.value)}
                        className="w-40 bg-white dark:bg-slate-900"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-500 dark:text-slate-400 mb-1">Person Type</label>
                      <select
                        value={personType}
                        onChange={(e) => setPersonType(e.target.value as any)}
                        className="w-36 px-3 py-2 border rounded-md text-sm bg-white dark:bg-slate-900 border-slate-300 dark:border-slate-700"
                      >
                        <option value="STUDENT">Students</option>
                        <option value="EMPLOYEE">Employees</option>
                      </select>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setRecords((prev) => prev.map((r) => ({ ...r, status: "PRESENT" })))}
                      className="text-xs text-emerald-700 border-emerald-300 hover:bg-emerald-50 dark:hover:bg-emerald-950/30"
                    >
                      Mark All Present
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setRecords((prev) => prev.map((r) => ({ ...r, status: "ABSENT" })))}
                      className="text-xs text-rose-700 border-rose-300 hover:bg-rose-50 dark:hover:bg-rose-950/30"
                    >
                      Mark All Absent
                    </Button>
                    <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700">
                      <Send className="mr-2 h-4 w-4" /> Save Records
                    </Button>
                  </div>
                </div>

                {/* Data Table */}
                <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-sm text-left">
                    <thead className="text-xs uppercase bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Person ID</th>
                        <th className="px-4 py-3">Type</th>
                        <th className="px-4 py-3">Date</th>
                        <th className="px-4 py-3">Attendance Status</th>
                        <th className="px-4 py-3">Arrival Time</th>
                        <th className="px-4 py-3">Remarks</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {records.map((rec) => {
                        const locked = isLocked(rec.date)
                        return (
                          <tr key={rec.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors">
                            <td className="px-4 py-3 font-semibold text-slate-900 dark:text-slate-100">{rec.person_id}</td>
                            <td className="px-4 py-3">
                              <Badge variant={rec.person_type === "STUDENT" ? "secondary" : "warning"}>{rec.person_type}</Badge>
                            </td>
                            <td className="px-4 py-3 text-slate-600 dark:text-slate-400">{rec.date}</td>
                            <td className="px-4 py-3">
                              <div className="flex items-center gap-1.5">
                                <button
                                  disabled={locked}
                                  onClick={() => handleMarkStatus(rec.id, "PRESENT")}
                                  className={`px-2.5 py-1 rounded-md text-xs font-semibold transition-all ${
                                    rec.status === "PRESENT"
                                      ? "bg-emerald-600 text-white shadow-sm"
                                      : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-400"
                                  }`}
                                >
                                  Present
                                </button>
                                <button
                                  disabled={locked}
                                  onClick={() => handleMarkStatus(rec.id, "ABSENT")}
                                  className={`px-2.5 py-1 rounded-md text-xs font-semibold transition-all ${
                                    rec.status === "ABSENT"
                                      ? "bg-rose-600 text-white shadow-sm"
                                      : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-400"
                                  }`}
                                >
                                  Absent
                                </button>
                                <button
                                  disabled={locked}
                                  onClick={() => handleMarkStatus(rec.id, "LATE")}
                                  className={`px-2.5 py-1 rounded-md text-xs font-semibold transition-all ${
                                    rec.status === "LATE"
                                      ? "bg-amber-500 text-white shadow-sm"
                                      : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-400"
                                  }`}
                                >
                                  Late
                                </button>
                                {rec.status === "LEAVE" && <Badge variant="outline">LEAVE</Badge>}
                              </div>
                            </td>
                            <td className="px-4 py-3 text-slate-600 dark:text-slate-400">{rec.arrival_time || "--:--"}</td>
                            <td className="px-4 py-3 text-slate-500 dark:text-slate-400 italic">{rec.remarks || "No remarks"}</td>
                            <td className="px-4 py-3 text-right">
                              {locked ? (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  className="text-xs text-indigo-600 border-indigo-200 dark:border-indigo-900"
                                  onClick={() => {
                                    setSelectedRecordForCorrection(rec)
                                    setIsCorrectionModalOpen(true)
                                  }}
                                >
                                  <Lock className="mr-1 h-3 w-3" /> Correction
                                </Button>
                              ) : (
                                <Badge variant="success">Editable</Badge>
                              )}
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </TabsContent>

            <TabsContent value="corrections" className="pt-4">
              <div className="space-y-4">
                <div className="flex justify-between items-center mb-2">
                  <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">Pending & Processed Corrections</h3>
                </div>
                <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-sm text-left">
                    <thead className="text-xs uppercase bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Correction ID</th>
                        <th className="px-4 py-3">Record ID</th>
                        <th className="px-4 py-3">Original Status</th>
                        <th className="px-4 py-3">Requested Status</th>
                        <th className="px-4 py-3">Reason</th>
                        <th className="px-4 py-3">Approval Status</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {corrections.map((corr) => (
                        <tr key={corr.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                          <td className="px-4 py-3 font-mono text-xs">{corr.id}</td>
                          <td className="px-4 py-3 font-mono text-xs">{corr.attendance_record_id}</td>
                          <td className="px-4 py-3">
                            <Badge variant="destructive">{corr.old_status}</Badge>
                          </td>
                          <td className="px-4 py-3">
                            <Badge variant="success">{corr.new_status}</Badge>
                          </td>
                          <td className="px-4 py-3 text-slate-600 dark:text-slate-400">{corr.reason}</td>
                          <td className="px-4 py-3">
                            <Badge variant={corr.status === "APPROVED" ? "success" : corr.status === "REJECTED" ? "destructive" : "warning"}>
                              {corr.status}
                            </Badge>
                          </td>
                          <td className="px-4 py-3 text-right">
                            {corr.status === "PENDING" && (
                              <div className="flex justify-end gap-1.5">
                                <Button
                                  size="sm"
                                  className="bg-emerald-600 text-white hover:bg-emerald-700 px-2 py-1 text-xs"
                                  onClick={() => handleApproveCorrection(corr.id)}
                                >
                                  <Check className="h-3.5 w-3.5 mr-1" /> Approve
                                </Button>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  className="text-rose-600 border-rose-200 hover:bg-rose-50 px-2 py-1 text-xs"
                                  onClick={() => handleRejectCorrection(corr.id)}
                                >
                                  <X className="h-3.5 w-3.5 mr-1" /> Reject
                                </Button>
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </TabsContent>

            <TabsContent value="leaves" className="pt-4">
              <div className="space-y-4">
                <div className="flex justify-between items-center mb-2">
                  <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">Submitted Leave Requests</h3>
                  <Button size="sm" onClick={() => setIsLeaveModalOpen(true)} className="bg-indigo-600 text-white hover:bg-indigo-700">
                    <Plus className="mr-2 h-4 w-4" /> New Leave Application
                  </Button>
                </div>
                <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-sm text-left">
                    <thead className="text-xs uppercase bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Leave ID</th>
                        <th className="px-4 py-3">Person ID</th>
                        <th className="px-4 py-3">Type</th>
                        <th className="px-4 py-3">Date Range</th>
                        <th className="px-4 py-3">Reason</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {leaves.map((l) => (
                        <tr key={l.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                          <td className="px-4 py-3 font-mono text-xs">{l.id}</td>
                          <td className="px-4 py-3 font-semibold">{l.person_id}</td>
                          <td className="px-4 py-3">
                            <Badge variant="secondary">{l.person_type}</Badge>
                          </td>
                          <td className="px-4 py-3 text-slate-600 dark:text-slate-400">
                            {l.start_date} to {l.end_date}
                          </td>
                          <td className="px-4 py-3 text-slate-600 dark:text-slate-400">{l.reason || "N/A"}</td>
                          <td className="px-4 py-3">
                            <Badge variant={l.status === "APPROVED" ? "success" : l.status === "REJECTED" ? "destructive" : "warning"}>
                              {l.status}
                            </Badge>
                          </td>
                          <td className="px-4 py-3 text-right">
                            {l.status === "SUBMITTED" && (
                              <Button
                                size="sm"
                                className="bg-emerald-600 text-white hover:bg-emerald-700 text-xs"
                                onClick={() => handleApproveLeave(l.id)}
                              >
                                <Check className="mr-1 h-3.5 w-3.5" /> Approve & Auto-Sync
                              </Button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </TabsContent>
          </Tabs>
        </CardHeader>
      </Card>

      {/* Modal: Submit Correction Request */}
      <Modal isOpen={isCorrectionModalOpen} onClose={() => setIsCorrectionModalOpen(false)} title="Submit Attendance Correction Request">
        <form onSubmit={handleCorrectionSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">Referenced Record</label>
            <p className="text-sm font-mono p-2 bg-slate-100 dark:bg-slate-800 rounded">
              {selectedRecordForCorrection?.id} ({selectedRecordForCorrection?.person_id} - {selectedRecordForCorrection?.date})
            </p>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">Requested New Status</label>
            <select
              value={correctionNewStatus}
              onChange={(e) => setCorrectionNewStatus(e.target.value)}
              className="w-full px-3 py-2 border rounded-md text-sm bg-white dark:bg-slate-900 border-slate-300 dark:border-slate-700"
            >
              <option value="PRESENT">PRESENT</option>
              <option value="EXCUSED">EXCUSED</option>
              <option value="LATE">LATE</option>
              <option value="HALF_DAY">HALF_DAY</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">Reason for Correction</label>
            <textarea
              required
              rows={3}
              value={correctionReason}
              onChange={(e) => setCorrectionReason(e.target.value)}
              placeholder="Explain why this historical record needs modification..."
              className="w-full px-3 py-2 border rounded-md text-sm bg-white dark:bg-slate-900 border-slate-300 dark:border-slate-700"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setIsCorrectionModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" className="bg-indigo-600 text-white hover:bg-indigo-700">
              Submit Request
            </Button>
          </div>
        </form>
      </Modal>

      {/* Modal: Apply Leave */}
      <Modal isOpen={isLeaveModalOpen} onClose={() => setIsLeaveModalOpen(false)} title="Submit Leave Request">
        <form onSubmit={handleLeaveSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">Person ID</label>
            <Input
              required
              placeholder="e.g. STU-9001 or EMP-401"
              value={leavePersonId}
              onChange={(e) => setLeavePersonId(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">Start Date</label>
              <Input required type="date" value={leaveStartDate} onChange={(e) => setLeaveStartDate(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">End Date</label>
              <Input required type="date" value={leaveEndDate} onChange={(e) => setLeaveEndDate(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">Reason</label>
            <textarea
              rows={3}
              value={leaveReason}
              onChange={(e) => setLeaveReason(e.target.value)}
              placeholder="Provide reason for leave..."
              className="w-full px-3 py-2 border rounded-md text-sm bg-white dark:bg-slate-900 border-slate-300 dark:border-slate-700"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setIsLeaveModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" className="bg-indigo-600 text-white hover:bg-indigo-700">
              Submit Leave
            </Button>
          </div>
        </form>
      </Modal>
    </PageContainer>
  )
}
