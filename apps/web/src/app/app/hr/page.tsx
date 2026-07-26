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
  OfflineBanner,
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
  CrudActions,
  CrudDeleteDialog,
} from "../../../components/crud"
import {
  Users,
  PlusCircle,
  CheckCircle,
  XCircle,
  Clock,
  Briefcase,
  DollarSign,
  Calendar,
  TrendingUp,
  UserX,
  Award,
  FileText,
} from "lucide-react"
import {
  useEmployees,
  useLeaves,
  useHireEmployee,
  useUpdateLeaveStatus,
  useTerminateEmployee,
} from "../../../hooks/useHR"
import type { Employee, LeaveRequest } from "../../../lib/api/hr"

type HRTab = "employees" | "leaves"

const DEPARTMENTS = [
  "Teaching",
  "Administration",
  "Finance",
  "IT",
  "Transport",
  "Hostel",
  "Security",
  "Maintenance",
]

const LEAVE_TYPES = [
  "Annual",
  "Sick",
  "Casual",
  "Maternity",
  "Paternity",
  "Emergency",
]

const statusColor = (status: Employee["status"]) => {
  switch (status) {
    case "ACTIVE":
      return "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/20 dark:text-emerald-400"
    case "ON_LEAVE":
      return "bg-amber-100 text-amber-700 dark:bg-amber-950/20 dark:text-amber-400"
    default:
      return "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
  }
}

const leaveStatusColor = (status: LeaveRequest["status"]) => {
  switch (status) {
    case "APPROVED":
      return "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/20 dark:text-emerald-400"
    case "REJECTED":
      return "bg-red-100 text-red-700 dark:bg-red-950/20 dark:text-red-400"
    default:
      return "bg-amber-100 text-amber-700 dark:bg-amber-950/20 dark:text-amber-400"
  }
}

export default function HRPage() {
  const [activeTab, setActiveTab] = React.useState<HRTab>("employees")
  const [searchQuery, setSearchQuery] = React.useState("")

  // ─── TanStack Query Hooks ──────────────────────────────────────────────────
  const {
    data: employees = [],
    isLoading: empLoading,
    error: empError,
    refetch: refetchEmployees,
  } = useEmployees()

  const {
    data: leaves = [],
    isLoading: leavesLoading,
    error: leavesError,
    refetch: refetchLeaves,
  } = useLeaves()

  const hireEmployeeMutation = useHireEmployee()
  const terminateEmployeeMutation = useTerminateEmployee()
  const updateLeaveStatusMutation = useUpdateLeaveStatus()

  // ─── Toast ────────────────────────────────────────────────────────────────
  const [toast, setToast] = React.useState<{
    message: string
    type: "success" | "error" | "info" | "warning"
  } | null>(null)

  const showToast = (
    message: string,
    type: "success" | "error" | "info" | "warning" = "info"
  ) => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  // ─── Hire Employee Drawer ─────────────────────────────────────────────────
  const [isHireOpen, setIsHireOpen] = React.useState(false)
  const [hireForm, setHireForm] = React.useState({
    first_name: "",
    last_name: "",
    email: "",
    department: "",
    designation: "",
    salary: "",
    join_date: new Date().toISOString().split("T")[0],
  })
  const [hireErrors, setHireErrors] = React.useState<Record<string, string>>({})

  const isHireFormDirty =
    hireForm.first_name.trim().length > 0 ||
    hireForm.last_name.trim().length > 0 ||
    hireForm.email.trim().length > 0

  const validateHireForm = () => {
    const errs: Record<string, string> = {}
    if (!hireForm.first_name.trim()) errs.first_name = "First name is required"
    if (!hireForm.last_name.trim()) errs.last_name = "Last name is required"
    if (!hireForm.email.trim()) errs.email = "Email is required"
    if (!hireForm.department) errs.department = "Department is required"
    if (!hireForm.designation.trim()) errs.designation = "Designation is required"
    return errs
  }

  const handleHireEmployee = (e: React.FormEvent) => {
    e.preventDefault()
    const errs = validateHireForm()
    if (Object.keys(errs).length > 0) {
      setHireErrors(errs)
      return
    }
    setHireErrors({})
    hireEmployeeMutation.mutate(
      {
        first_name: hireForm.first_name.trim(),
        last_name: hireForm.last_name.trim(),
        email: hireForm.email.trim(),
        department: hireForm.department,
        designation: hireForm.designation.trim(),
        salary: hireForm.salary ? parseFloat(hireForm.salary) : undefined,
        join_date: hireForm.join_date || undefined,
      },
      {
        onSuccess: () => {
          showToast("Employee hired successfully", "success")
          setIsHireOpen(false)
          setHireForm({
            first_name: "",
            last_name: "",
            email: "",
            department: "",
            designation: "",
            salary: "",
            join_date: new Date().toISOString().split("T")[0],
          })
        },
        onError: (err) =>
          showToast(err.message || "Failed to hire employee", "error"),
      }
    )
  }

  const closeHireDrawer = () => {
    if (isHireFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsHireOpen(false)
    setHireErrors({})
  }

  // ─── Terminate Employee Confirmation ──────────────────────────────────────
  const [terminateTarget, setTerminateTarget] = React.useState<Employee | null>(null)

  const handleTerminate = () => {
    if (!terminateTarget) return
    terminateEmployeeMutation.mutate(terminateTarget.id, {
      onSuccess: () => {
        showToast(`${terminateTarget.first_name} ${terminateTarget.last_name} terminated`, "info")
        setTerminateTarget(null)
      },
      onError: (err) =>
        showToast(err.message || "Failed to terminate employee", "error"),
    })
  }

  // ─── Leave Status Handlers ─────────────────────────────────────────────────
  const handleLeaveAction = (id: string, status: "APPROVED" | "REJECTED") => {
    updateLeaveStatusMutation.mutate(
      { id, input: { status } },
      {
        onSuccess: () =>
          showToast(
            `Leave request ${status.toLowerCase()}`,
            status === "APPROVED" ? "success" : "error"
          ),
        onError: (err) =>
          showToast(err.message || "Failed to update leave", "error"),
      }
    )
  }

  // ─── Filtered Data ────────────────────────────────────────────────────────
  const filteredEmployees = employees.filter((emp) => {
    const q = searchQuery.toLowerCase()
    return (
      emp.first_name.toLowerCase().includes(q) ||
      emp.last_name.toLowerCase().includes(q) ||
      emp.email.toLowerCase().includes(q) ||
      emp.department.toLowerCase().includes(q)
    )
  })

  const filteredLeaves = leaves.filter((l) => {
    const q = searchQuery.toLowerCase()
    return (
      l.employee_name.toLowerCase().includes(q) ||
      l.leave_type.toLowerCase().includes(q)
    )
  })

  // ─── KPI Numbers ──────────────────────────────────────────────────────────
  const totalActive = employees.filter((e) => e.status === "ACTIVE").length
  const onLeave = employees.filter((e) => e.status === "ON_LEAVE").length
  const pendingLeaves = leaves.filter((l) => l.status === "PENDING").length
  const departments = [...new Set(employees.map((e) => e.department))].length
  const totalPayroll = employees.reduce((sum, e) => sum + (e.salary ?? 0), 0)

  // ─── Column Definitions ───────────────────────────────────────────────────
  const employeeColumns = [
    {
      header: "Employee",
      accessor: (emp: Employee) => (
        <div>
          <p className="font-semibold text-slate-900 dark:text-slate-100">
            {emp.first_name} {emp.last_name}
          </p>
          <p className="text-xs text-slate-500">{emp.email}</p>
        </div>
      ),
    },
    {
      header: "Department",
      accessor: (emp: Employee) => (
        <div>
          <p className="font-medium text-slate-700 dark:text-slate-300">{emp.designation}</p>
          <p className="text-xs text-slate-500">{emp.department}</p>
        </div>
      ),
    },
    {
      header: "Salary",
      accessor: (emp: Employee) =>
        emp.salary ? (
          <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">
            ${emp.salary.toLocaleString()}
          </span>
        ) : (
          <span className="text-slate-400 text-xs">—</span>
        ),
    },
    {
      header: "Status",
      accessor: (emp: Employee) => (
        <Badge className={statusColor(emp.status)}>
          {emp.status.replace("_", " ")}
        </Badge>
      ),
    },
    {
      header: "Join Date",
      accessor: (emp: Employee) => (
        <span className="text-xs text-slate-500">
          {emp.join_date ? new Date(emp.join_date).toLocaleDateString() : "—"}
        </span>
      ),
    },
    {
      header: "Actions",
      accessor: (emp: Employee) => (
        <CrudActions
          canView={false}
          canEdit={false}
          canDelete={emp.status !== "INACTIVE"}
          onDelete={() => setTerminateTarget(emp)}
        />
      ),
    },
  ]

  const leaveColumns = [
    {
      header: "Employee",
      accessor: (l: LeaveRequest) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">
          {l.employee_name}
        </span>
      ),
    },
    {
      header: "Leave Type",
      accessor: (l: LeaveRequest) => (
        <Badge className="bg-indigo-100 text-indigo-700 dark:bg-indigo-950/20 dark:text-indigo-400">
          {l.leave_type}
        </Badge>
      ),
    },
    {
      header: "Duration",
      accessor: (l: LeaveRequest) => (
        <div className="text-xs text-slate-600 dark:text-slate-400">
          <p>{new Date(l.start_date).toLocaleDateString()}</p>
          <p className="text-slate-400">→ {new Date(l.end_date).toLocaleDateString()}</p>
        </div>
      ),
    },
    {
      header: "Reason",
      accessor: (l: LeaveRequest) => (
        <span className="text-xs text-slate-600 dark:text-slate-400 truncate max-w-[200px] block">
          {l.reason || "—"}
        </span>
      ),
    },
    {
      header: "Status",
      accessor: (l: LeaveRequest) => (
        <Badge className={leaveStatusColor(l.status)}>{l.status}</Badge>
      ),
    },
    {
      header: "Actions",
      accessor: (l: LeaveRequest) =>
        l.status === "PENDING" ? (
          <div className="flex gap-1.5">
            <Button
              size="sm"
              className="bg-emerald-600 hover:bg-emerald-700 text-white h-7 px-2 text-xs"
              onClick={() => handleLeaveAction(l.id, "APPROVED")}
              disabled={updateLeaveStatusMutation.isPending}
            >
              <CheckCircle className="h-3.5 w-3.5 mr-1" /> Approve
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="border-red-300 text-red-600 hover:bg-red-50 h-7 px-2 text-xs"
              onClick={() => handleLeaveAction(l.id, "REJECTED")}
              disabled={updateLeaveStatusMutation.isPending}
            >
              <XCircle className="h-3.5 w-3.5 mr-1" /> Reject
            </Button>
          </div>
        ) : (
          <span className="text-xs text-slate-400">Reviewed</span>
        ),
    },
  ]

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title="Human Resources"
          description="Manage employee records, payroll, leave requests, and departmental performance."
          actions={
            <Button
              size="sm"
              className="bg-indigo-600 text-white hover:bg-indigo-700"
              onClick={() => setIsHireOpen(true)}
            >
              <PlusCircle className="mr-2 h-4 w-4" />
              Hire Employee
            </Button>
          }
        />

        {/* KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
          {[
            {
              label: "Active Staff",
              value: totalActive,
              icon: Users,
              color: "text-emerald-600",
              bg: "bg-emerald-50 dark:bg-emerald-950/20",
            },
            {
              label: "On Leave",
              value: onLeave,
              icon: Clock,
              color: "text-amber-600",
              bg: "bg-amber-50 dark:bg-amber-950/20",
            },
            {
              label: "Pending Leaves",
              value: pendingLeaves,
              icon: FileText,
              color: "text-red-600",
              bg: "bg-red-50 dark:bg-red-950/20",
            },
            {
              label: "Departments",
              value: departments,
              icon: Briefcase,
              color: "text-indigo-600",
              bg: "bg-indigo-50 dark:bg-indigo-950/20",
            },
            {
              label: "Monthly Payroll",
              value: totalPayroll > 0 ? `$${(totalPayroll / 1000).toFixed(0)}k` : "—",
              icon: DollarSign,
              color: "text-violet-600",
              bg: "bg-violet-50 dark:bg-violet-950/20",
            },
          ].map(({ label, value, icon: Icon, color, bg }) => (
            <Card
              key={label}
              className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800"
            >
              <CardContent className="p-4 flex items-center gap-3">
                <div className={`p-2 rounded-lg ${bg}`}>
                  <Icon className={`h-5 w-5 ${color}`} />
                </div>
                <div>
                  <p className="text-xs text-slate-500">{label}</p>
                  <p className="text-xl font-bold text-slate-800 dark:text-slate-100">
                    {empLoading ? "—" : value}
                  </p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        <CrudToolbar
          onSearch={setSearchQuery}
          searchPlaceholder="Search employees, departments..."
          canCreate={false}
        />

        <Tabs
          value={activeTab}
          onValueChange={(val: any) => setActiveTab(val)}
          className="mt-4"
        >
          <TabsList>
            <TabsTrigger value="employees">
              <Users className="mr-2 h-4 w-4" />
              Employees ({filteredEmployees.length})
            </TabsTrigger>
            <TabsTrigger value="leaves">
              <Calendar className="mr-2 h-4 w-4" />
              Leave Requests
              {pendingLeaves > 0 && (
                <Badge className="ml-2 bg-red-500 text-white text-[10px] px-1.5 py-0 h-4">
                  {pendingLeaves}
                </Badge>
              )}
            </TabsTrigger>
          </TabsList>

          {/* Employees Tab */}
          <TabsContent value="employees" className="mt-4">
            <CrudTable
              columns={employeeColumns}
              data={filteredEmployees}
              isLoading={empLoading}
              error={empError ? empError.message : null}
              onRetry={refetchEmployees}
              entityName="employees"
            />
          </TabsContent>

          {/* Leave Requests Tab */}
          <TabsContent value="leaves" className="mt-4">
            {/* Leave summary bar */}
            <div className="flex gap-4 mb-4 text-xs text-slate-600 dark:text-slate-400 flex-wrap">
              {(["PENDING", "APPROVED", "REJECTED"] as const).map((s) => {
                const count = leaves.filter((l) => l.status === s).length
                return (
                  <div key={s} className="flex items-center gap-1">
                    <span
                      className={`inline-block w-2 h-2 rounded-full ${
                        s === "APPROVED"
                          ? "bg-emerald-500"
                          : s === "REJECTED"
                          ? "bg-red-500"
                          : "bg-amber-500"
                      }`}
                    />
                    <span>
                      {s}: <strong>{count}</strong>
                    </span>
                  </div>
                )
              })}
            </div>

            <CrudTable
              columns={leaveColumns}
              data={filteredLeaves}
              isLoading={leavesLoading}
              error={leavesError ? leavesError.message : null}
              onRetry={refetchLeaves}
              entityName="leave requests"
            />
          </TabsContent>
        </Tabs>

        {/* Department Performance Overview */}
        {!empLoading && employees.length > 0 && (
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 mt-6">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-indigo-500" />
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-100">
                  Department Headcount Overview
                </CardTitle>
              </div>
            </CardHeader>
            <CardContent className="pt-4">
              <div className="space-y-3">
                {Array.from(
                  employees.reduce((acc, emp) => {
                    acc.set(emp.department, (acc.get(emp.department) ?? 0) + 1)
                    return acc
                  }, new Map<string, number>())
                )
                  .sort((a, b) => b[1] - a[1])
                  .map(([dept, count]) => {
                    const pct = Math.round((count / employees.length) * 100)
                    return (
                      <div key={dept} className="space-y-1">
                        <div className="flex justify-between text-xs">
                          <span className="font-medium text-slate-700 dark:text-slate-300">
                            {dept}
                          </span>
                          <span className="text-slate-500">
                            {count} staff ({pct}%)
                          </span>
                        </div>
                        <div className="h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-indigo-500 rounded-full transition-all duration-500"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    )
                  })}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Hire Employee Drawer */}
        <CrudDrawer
          isOpen={isHireOpen}
          onClose={closeHireDrawer}
          title="Hire New Employee"
          isSubmitting={hireEmployeeMutation.isPending}
          onSubmit={handleHireEmployee}
        >
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                First Name <span className="text-red-500">*</span>
              </label>
              <Input
                value={hireForm.first_name}
                onChange={(e) =>
                  setHireForm((f) => ({ ...f, first_name: e.target.value }))
                }
                placeholder="e.g. Sarah"
                autoFocus
              />
              {hireErrors.first_name && (
                <p className="text-xs text-red-600">{hireErrors.first_name}</p>
              )}
            </div>
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                Last Name <span className="text-red-500">*</span>
              </label>
              <Input
                value={hireForm.last_name}
                onChange={(e) =>
                  setHireForm((f) => ({ ...f, last_name: e.target.value }))
                }
                placeholder="e.g. Connor"
              />
              {hireErrors.last_name && (
                <p className="text-xs text-red-600">{hireErrors.last_name}</p>
              )}
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Email Address <span className="text-red-500">*</span>
            </label>
            <Input
              type="email"
              value={hireForm.email}
              onChange={(e) =>
                setHireForm((f) => ({ ...f, email: e.target.value }))
              }
              placeholder="e.g. sarah.c@academy.edu"
            />
            {hireErrors.email && (
              <p className="text-xs text-red-600">{hireErrors.email}</p>
            )}
          </div>

          <SelectInput
            id="hire-department"
            label="Department *"
            value={hireForm.department}
            onChange={(e) =>
              setHireForm((f) => ({ ...f, department: e.target.value }))
            }
            options={[
              { value: "", label: "-- Select Department --" },
              ...DEPARTMENTS.map((d) => ({ value: d, label: d })),
            ]}
          />
          {hireErrors.department && (
            <p className="text-xs text-red-600 -mt-2">{hireErrors.department}</p>
          )}

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Designation / Role <span className="text-red-500">*</span>
            </label>
            <Input
              value={hireForm.designation}
              onChange={(e) =>
                setHireForm((f) => ({ ...f, designation: e.target.value }))
              }
              placeholder="e.g. Senior Science Teacher"
            />
            {hireErrors.designation && (
              <p className="text-xs text-red-600">{hireErrors.designation}</p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                Monthly Salary ($)
              </label>
              <Input
                type="number"
                value={hireForm.salary}
                onChange={(e) =>
                  setHireForm((f) => ({ ...f, salary: e.target.value }))
                }
                placeholder="e.g. 4500"
              />
            </div>
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                Join Date
              </label>
              <Input
                type="date"
                value={hireForm.join_date}
                onChange={(e) =>
                  setHireForm((f) => ({ ...f, join_date: e.target.value }))
                }
              />
            </div>
          </div>
        </CrudDrawer>

        {/* Terminate Confirmation */}
        <CrudDeleteDialog
          isOpen={!!terminateTarget}
          onClose={() => setTerminateTarget(null)}
          onConfirm={handleTerminate}
          isDeleting={terminateEmployeeMutation.isPending}
          entityName="employee"
          entityLabel={
            terminateTarget
              ? `${terminateTarget.first_name} ${terminateTarget.last_name}`
              : undefined
          }
        />

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    </>
  )
}
