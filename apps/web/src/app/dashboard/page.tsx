"use client"

import * as React from "react"
import { useAuth } from "../../context/AuthContext"
import { useDashboardKPIs, useRoleDashboard } from "../../hooks/useDashboard"
import { dashboardApi } from "../../lib/api/dashboard"
import {
  PageContainer,
  PageHeader,
  KPICard,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  Button,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
  ChartCard,
  ActivityTimeline,
  Toast,
  OfflineBanner,
} from "../../components/ui"
import {
  Users,
  DollarSign,
  Calendar,
  UserPlus,
  PlusCircle,
  FileText,
  BookOpen,
  Bus,
  Home,
  CheckSquare,
  Bell,
  Clock,
  ArrowRight,
  TrendingUp,
  Percent,
} from "lucide-react"
import Link from "next/link"
export default function DashboardPage() {
  const { user } = useAuth()
  const { data: kpiResult, isLoading, error, refetch } = useDashboardKPIs()
  const { data: roleDashboard, isLoading: isRoleLoading, refetch: refetchRole } = useRoleDashboard()
  const [showPersonalizeModal, setShowPersonalizeModal] = React.useState(false)
  const [personalizeWidgets, setPersonalizeWidgets] = React.useState<any[]>([])

  React.useEffect(() => {
    if (roleDashboard?.sections?.[0]?.widgets) {
      setPersonalizeWidgets(roleDashboard.sections[0].widgets)
    }
  }, [roleDashboard])

  const toggleWidgetVisibilityLocal = (wId: string) => {
    setPersonalizeWidgets(prev => prev.map(w => w.widgetId === wId ? { ...w, visible: !w.visible } : w))
  }

  const moveWidgetOrderLocal = (idx: number, dir: "up" | "down") => {
    const nextIdx = dir === "up" ? idx - 1 : idx + 1
    if (nextIdx < 0 || nextIdx >= personalizeWidgets.length) return
    const updated = [...personalizeWidgets]
    const temp = updated[idx]
    updated[idx] = updated[nextIdx]
    updated[nextIdx] = temp
    updated.forEach((w, i) => { w.order = i + 1 })
    setPersonalizeWidgets(updated)
  }

  const handleSavePreferences = async () => {
    try {
      const payload = personalizeWidgets.map(w => ({
        widget_id: w.widgetId,
        size: w.size || "sm",
        order: w.order,
        visible: w.visible
      }))
      await dashboardApi.savePreferences(payload)
      setToast({ message: "Dashboard layout updated successfully", type: "success" })
      setTimeout(() => setToast(null), 3000)
      refetchRole()
      setShowPersonalizeModal(false)
    } catch (err: any) {
      setToast({ message: err.message || "Failed to save layout preferences", type: "error" })
      setTimeout(() => setToast(null), 3000)
    }
  }

  const getWidgetIcon = (id: string) => {
    switch (id) {
      case "total_tenants":
      case "total_students":
      case "child_attendance":
      case "staff_attendance":
        return <Users className="h-5 w-5" />
      case "mrr":
      case "revenue_ytd":
      case "fee_today":
      case "due_fees":
      case "collected_month":
      case "fines_overdue":
      case "fuel_ytd":
        return <DollarSign className="h-5 w-5" />
      case "active_subs":
      case "active_routes":
        return <TrendingUp className="h-5 w-5" />
      case "today_periods":
        return <Calendar className="h-5 w-5" />
      case "grading_pending":
      case "pending_homework":
        return <BookOpen className="h-5 w-5" />
      case "defaulters":
      case "open_leaves":
      case "sla_breached":
        return <Bell className="h-5 w-5" />
      case "books_loaned":
        return <BookOpen className="h-5 w-5" />
      case "leads_today":
        return <UserPlus className="h-5 w-5" />
      case "open_tickets":
        return <CheckSquare className="h-5 w-5" />
      default:
        return <Users className="h-5 w-5" />
    }
  }

  const [activeChartTab, setActiveChartTab] = React.useState("admissions")
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" | "info" } | null>(null)
  
  // Interactive Tasks List state
  const [tasks, setTasks] = React.useState([
    { id: "task_1", text: "Verify target grade for 5 new applicants", completed: false },
    { id: "task_2", text: "Assign driver to Route 3 (North Expressway)", completed: true },
    { id: "task_3", text: "Grade Chapter 3 Math Problem Set submissions", completed: false },
    { id: "task_4", text: "Update mess allocation schedule for Hostel Wing B", completed: false },
  ])

  const toggleTask = (id: string) => {
    setTasks(prev => prev.map(t => t.id === id ? { ...t, completed: !t.completed } : t))
    setToast({ message: "Task status updated", type: "success" })
    setTimeout(() => setToast(null), 3000)
  }

  // Activity Timeline Events
  const activityEvents = [
    {
      id: "act_1",
      title: "New student registration submitted",
      description: "Amara Okeke (Grade 10) applied online",
      timestamp: "10 minutes ago",
      type: "success" as const,
      icon: <UserPlus className="h-3 w-3" />,
    },
    {
      id: "act_2",
      title: "Vehicle fuel log uploaded",
      description: "Bus #DL-2C-9801 driver submitted weekly fuel log",
      timestamp: "1 hour ago",
      type: "info" as const,
      icon: <Bus className="h-3 w-3" />,
    },
    {
      id: "act_3",
      title: "Low attendance warning triggered",
      description: "Grade 11-A average attendance dropped below 90%",
      timestamp: "3 hours ago",
      type: "warning" as const,
      icon: <Bell className="h-3 w-3" />,
    },
    {
      id: "act_4",
      title: "LMS Assignment Created",
      description: "Introduction to Calculus - Chapter 1 Quiz added by Prof. Alvi",
      timestamp: "5 hours ago",
      type: "info" as const,
      icon: <BookOpen className="h-3 w-3" />,
    },
  ]

  // Fallbacks if backend doesn't return data yet
  const kpis = kpiResult?.data || {
    totalStudents: 1248,
    totalApplicants: 87,
    activeFeePlans: 12,
    totalCourses: 15,
  }

  const kpiErrors = kpiResult?.errors || []

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title={`Welcome Back, ${user?.name || "User"}`}
          description="Education OS Enterprise administrative oversight dashboard."
          actions={
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="outline"
                onClick={() => setShowPersonalizeModal(true)}
              >
                <TrendingUp className="mr-2 h-4 w-4" />
                Personalize
              </Button>
              <Link href="/app/student">
                <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700">
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Add Student
                </Button>
              </Link>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  setToast({ message: "Generating PDF Executive Report...", type: "info" })
                  setTimeout(() => setToast({ message: "Report ready for download", type: "success" }), 2000)
                }}
              >
                <FileText className="mr-2 h-4 w-4" />
                Generate Report
              </Button>
            </div>
          }
        />

        {kpiErrors.length > 0 && (
          <div className="mb-4 p-3 bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900/50 rounded-lg text-xs text-amber-800 dark:text-amber-300 flex items-center justify-between">
            <span>Some dashboard KPIs are currently serving offline fallback data (Failed: {kpiErrors.join(", ")}).</span>
            <Button size="sm" variant="ghost" onClick={() => refetch()} className="text-amber-800 dark:text-amber-300 hover:bg-amber-100 dark:hover:bg-amber-900/30">Retry Sync</Button>
          </div>
        )}

        {/* KPI Grid */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {roleDashboard?.sections?.[0]?.widgets ? (
            roleDashboard.sections[0].widgets
              .filter((w: any) => w.visible)
              .map((w: any) => (
                <KPICard
                  key={w.widgetId}
                  title={w.config?.title || w.widgetId}
                  value={isRoleLoading ? "..." : (w.config?.value !== undefined ? w.config.value.toLocaleString() : "0")}
                  description={`Dynamic ${w.size || "sm"} widget`}
                  icon={getWidgetIcon(w.widgetId)}
                  trend={{ value: "+1.2%", isPositive: true }}
                />
              ))
          ) : (
            <>
              <KPICard
                title="Total Students"
                value={isLoading ? "..." : kpis.totalStudents.toLocaleString()}
                description="Active institutional enrollments"
                icon={<Users className="h-5 w-5" />}
                trend={{ value: "+3.4%", isPositive: true }}
              />
              <KPICard
                title="New Applicants"
                value={isLoading ? "..." : kpis.totalApplicants.toLocaleString()}
                description="Applications awaiting review"
                icon={<UserPlus className="h-5 w-5" />}
                trend={{ value: "+12.1%", isPositive: true }}
              />
              <KPICard
                title="Active Fee Plans"
                value={isLoading ? "..." : kpis.activeFeePlans.toLocaleString()}
                description="Standard tuition fee schedules"
                icon={<DollarSign className="h-5 w-5" />}
                trend={{ value: "+2.0%", isPositive: true }}
              />
              <KPICard
                title="LMS Courses"
                value={isLoading ? "..." : kpis.totalCourses.toLocaleString()}
                description="Active learning modules online"
                icon={<BookOpen className="h-5 w-5" />}
                trend={{ value: "+8.3%", isPositive: true }}
              />
            </>
          )}
        </div>

        {/* Main Charts and Status Section */}
        <div className="grid gap-6 lg:grid-cols-3 mt-6">
          {/* Charts Card */}
          <ChartCard
            title="Institutional Analytics Trends"
            description="Visualizing key performance indicators over the last 6 months"
            className="lg:col-span-2"
            chartHeight={270}
            isLoading={isLoading}
            actions={
              <Tabs value={activeChartTab} onValueChange={setActiveChartTab}>
                <TabsList className="bg-slate-100 dark:bg-slate-800 p-0.5">
                  <TabsTrigger value="admissions" className="text-xs py-1 px-2.5">Admissions</TabsTrigger>
                  <TabsTrigger value="revenue" className="text-xs py-1 px-2.5">Revenue</TabsTrigger>
                  <TabsTrigger value="attendance" className="text-xs py-1 px-2.5">Attendance</TabsTrigger>
                </TabsList>
              </Tabs>
            }
          >
            <div className="h-full w-full pt-4 flex flex-col justify-between">
              {activeChartTab === "admissions" && (
                <>
                  <div className="flex justify-between items-center px-2">
                    <div className="flex gap-4 text-xs">
                      <div className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 bg-indigo-500 rounded-full" /> Applications</div>
                      <div className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 bg-emerald-500 rounded-full" /> Admissions Approved</div>
                    </div>
                    <span className="text-xs text-slate-500 dark:text-slate-400">Total YTD: 412 Applications</span>
                  </div>
                  {/* SVG Chart */}
                  <div className="flex-1 w-full flex items-end justify-between px-2 pt-6 pb-2">
                    {[
                      { m: "Jan", a: 45, app: 35 },
                      { m: "Feb", a: 65, app: 48 },
                      { m: "Mar", a: 95, app: 72 },
                      { m: "Apr", a: 110, app: 90 },
                      { m: "May", a: 80, app: 65 },
                      { m: "Jun", a: 120, app: 102 },
                    ].map((item, idx) => (
                      <div key={idx} className="flex flex-col items-center flex-1 group">
                        <div className="w-full flex justify-center gap-1 h-32 items-end">
                          <div
                            className="w-3 bg-indigo-500/80 hover:bg-indigo-500 dark:bg-indigo-600/80 dark:hover:bg-indigo-600 rounded-t transition-all"
                            style={{ height: `${(item.a / 130) * 100}%` }}
                            title={`Applications: ${item.a}`}
                          />
                          <div
                            className="w-3 bg-emerald-500/80 hover:bg-emerald-500 dark:bg-emerald-600/80 dark:hover:bg-emerald-600 rounded-t transition-all"
                            style={{ height: `${(item.app / 130) * 100}%` }}
                            title={`Approved: ${item.app}`}
                          />
                        </div>
                        <span className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-2">
                          {item.m}
                        </span>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {activeChartTab === "revenue" && (
                <>
                  <div className="flex justify-between items-center px-2">
                    <span className="text-xs font-medium text-slate-600 dark:text-slate-300">Revenue Collections ($ USD)</span>
                    <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 flex items-center">
                      <TrendingUp className="h-3 w-3 mr-1" /> Target Met (104%)
                    </span>
                  </div>
                  <div className="flex-1 w-full flex items-end justify-between px-2 pt-6 pb-2">
                    {[
                      { m: "Jan", v: 22000 },
                      { m: "Feb", v: 28000 },
                      { m: "Mar", v: 35000 },
                      { m: "Apr", v: 48000 },
                      { m: "May", v: 41000 },
                      { m: "Jun", v: 54000 },
                    ].map((item, idx) => (
                      <div key={idx} className="flex flex-col items-center flex-1">
                        <div className="w-full flex justify-center h-32 items-end">
                          <div
                            className="w-5 bg-gradient-to-t from-indigo-600 to-indigo-400 hover:opacity-90 rounded-t transition-all"
                            style={{ height: `${(item.v / 60000) * 100}%` }}
                            title={`Revenue: $${item.v}`}
                          />
                        </div>
                        <span className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-2">
                          {item.m}
                        </span>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {activeChartTab === "attendance" && (
                <>
                  <div className="flex justify-between items-center px-2">
                    <span className="text-xs font-medium text-slate-600 dark:text-slate-300">Overall Daily Student Attendance %</span>
                    <span className="text-xs text-slate-500 dark:text-slate-400">Target: 95.0%</span>
                  </div>
                  <div className="flex-1 w-full flex items-end justify-between px-2 pt-6 pb-2">
                    {[
                      { m: "Jan", v: 93.4 },
                      { m: "Feb", v: 94.1 },
                      { m: "Mar", v: 95.8 },
                      { m: "Apr", v: 92.5 },
                      { m: "May", v: 94.8 },
                      { m: "Jun", v: 96.2 },
                    ].map((item, idx) => (
                      <div key={idx} className="flex flex-col items-center flex-1">
                        <div className="w-full flex flex-col justify-end h-32 items-center space-y-1">
                          <span className="text-[10px] text-indigo-600 dark:text-indigo-400 font-semibold">{item.v}%</span>
                          <div
                            className="w-4 bg-indigo-500/20 dark:bg-indigo-600/20 border-t-2 border-indigo-500 dark:border-indigo-600 rounded-t w-full max-w-[20px] transition-all"
                            style={{ height: `${(item.v / 100) * 100}%` }}
                          />
                        </div>
                        <span className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-2">
                          {item.m}
                        </span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </ChartCard>

          {/* Quick Stats & Actions */}
          <div className="space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Module Resource Metrics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {/* Library Stat */}
                <div className="space-y-1">
                  <div className="flex justify-between text-xs font-semibold">
                    <span className="text-slate-600 dark:text-slate-400 flex items-center"><BookOpen className="h-3.5 w-3.5 mr-1 text-indigo-500" /> Library Books Issued</span>
                    <span>1,894 / 3,000</span>
                  </div>
                  <div className="w-full h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-indigo-500 rounded-full" style={{ width: "63.1%" }} />
                  </div>
                </div>

                {/* Hostel Stat */}
                <div className="space-y-1">
                  <div className="flex justify-between text-xs font-semibold">
                    <span className="text-slate-600 dark:text-slate-400 flex items-center"><Home className="h-3.5 w-3.5 mr-1 text-emerald-500" /> Hostel Bed Occupancy</span>
                    <span>84.2%</span>
                  </div>
                  <div className="w-full h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-500 rounded-full" style={{ width: "84.2%" }} />
                  </div>
                </div>

                {/* Transport Stat */}
                <div className="space-y-1">
                  <div className="flex justify-between text-xs font-semibold">
                    <span className="text-slate-600 dark:text-slate-400 flex items-center"><Bus className="h-3.5 w-3.5 mr-1 text-amber-500" /> Active Commuters</span>
                    <span>421 Students</span>
                  </div>
                  <div className="w-full h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-amber-500 rounded-full" style={{ width: "72.4%" }} />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">System Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-2">
                <Link href="/app/lms" className="w-full">
                  <Button variant="outline" className="w-full text-xs justify-start h-10 hover:bg-indigo-50 dark:hover:bg-indigo-950/20 border-slate-200 dark:border-slate-800">
                    <BookOpen className="mr-2 h-4 w-4 text-indigo-500" /> LMS Curriculums
                  </Button>
                </Link>
                <Link href="/app/transport" className="w-full">
                  <Button variant="outline" className="w-full text-xs justify-start h-10 hover:bg-indigo-50 dark:hover:bg-indigo-950/20 border-slate-200 dark:border-slate-800">
                    <Bus className="mr-2 h-4 w-4 text-indigo-500" /> Fleet Routes
                  </Button>
                </Link>
                <Link href="/app/hostel" className="w-full">
                  <Button variant="outline" className="w-full text-xs justify-start h-10 hover:bg-indigo-50 dark:hover:bg-indigo-950/20 border-slate-200 dark:border-slate-800">
                    <Home className="mr-2 h-4 w-4 text-indigo-500" /> Hostel Rooms
                  </Button>
                </Link>
                <Link href="/app/student" className="w-full">
                  <Button variant="outline" className="w-full text-xs justify-start h-10 hover:bg-indigo-50 dark:hover:bg-indigo-950/20 border-slate-200 dark:border-slate-800">
                    <Users className="mr-2 h-4 w-4 text-indigo-500" /> Student Profile
                  </Button>
                </Link>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Dynamic Activity, Tasks, and Notifications */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 mt-6">
          {/* Today's Activity */}
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
              <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200 flex items-center">
                <Clock className="h-4 w-4 mr-2 text-indigo-500" /> System Activity Timeline
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-4">
              <ActivityTimeline events={activityEvents} isLoading={isLoading} />
            </CardContent>
          </Card>

          {/* Pending Tasks */}
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row items-center justify-between">
              <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200 flex items-center">
                <CheckSquare className="h-4 w-4 mr-2 text-indigo-500" /> My Pending Tasks
              </CardTitle>
              <span className="text-xs bg-indigo-50 dark:bg-indigo-950/30 text-indigo-600 dark:text-indigo-400 px-2 py-0.5 rounded-full font-semibold">
                {tasks.filter(t => !t.completed).length} pending
              </span>
            </CardHeader>
            <CardContent className="pt-4">
              <ul className="space-y-3" role="list">
                {tasks.map(task => (
                  <li
                    key={task.id}
                    onClick={() => toggleTask(task.id)}
                    className="flex items-start gap-3 p-2 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800/40 cursor-pointer transition-colors"
                  >
                    <input
                      type="checkbox"
                      checked={task.completed}
                      readOnly
                      className="mt-1 h-3.5 w-3.5 text-indigo-600 border-slate-300 rounded focus:ring-indigo-500"
                    />
                    <span className={`text-xs text-slate-700 dark:text-slate-300 font-medium ${task.completed ? "line-through text-slate-400 dark:text-slate-500" : ""}`}>
                      {task.text}
                    </span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* System Notifications */}
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
              <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200 flex items-center">
                <Bell className="h-4 w-4 mr-2 text-indigo-500" /> Alerts & Notifications
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-4 space-y-3">
              <div className="p-3 bg-red-50 dark:bg-red-950/20 border border-red-100 dark:border-red-900/30 rounded-lg flex items-start gap-2.5">
                <span className="w-2 h-2 bg-red-500 rounded-full mt-1.5 flex-shrink-0" />
                <div>
                  <h4 className="text-xs font-bold text-red-800 dark:text-red-400">Database backup alert</h4>
                  <p className="text-[10px] text-red-700 dark:text-red-300 mt-0.5">Last night&apos;s automatic backup failed verification. Retry required.</p>
                </div>
              </div>

              <div className="p-3 bg-amber-50 dark:bg-amber-950/20 border border-amber-100 dark:border-amber-900/30 rounded-lg flex items-start gap-2.5">
                <span className="w-2 h-2 bg-amber-500 rounded-full mt-1.5 flex-shrink-0" />
                <div>
                  <h4 className="text-xs font-bold text-amber-800 dark:text-amber-400">Fee Payment Reminder</h4>
                  <p className="text-[10px] text-amber-700 dark:text-amber-300 mt-0.5">Term 2 tuition payment reminder has not been dispatched to parents.</p>
                </div>
              </div>

              <div className="p-3 bg-indigo-50 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/30 rounded-lg flex items-start gap-2.5">
                <span className="w-2 h-2 bg-indigo-500 rounded-full mt-1.5 flex-shrink-0" />
                <div>
                  <h4 className="text-xs font-bold text-indigo-800 dark:text-indigo-400">System Update Installed</h4>
                  <p className="text-[10px] text-indigo-700 dark:text-indigo-300 mt-0.5">Version 2.4.1 deployment completed. All server zones reporting healthy status.</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>

      {showPersonalizeModal && (
        <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full overflow-hidden shadow-xl">
            <div className="p-4 border-b border-slate-100 dark:border-slate-800 flex justify-between items-center">
              <h3 className="text-sm font-bold text-slate-800 dark:text-slate-200">Personalize Dashboard Widgets</h3>
              <Button size="sm" variant="ghost" className="text-slate-500 hover:text-slate-700" onClick={() => setShowPersonalizeModal(false)}>✕</Button>
            </div>
            <div className="p-4 max-h-[300px] overflow-y-auto space-y-3">
              {personalizeWidgets.map((w, idx) => (
                <div key={w.widgetId} className="flex items-center justify-between p-2.5 bg-slate-50 dark:bg-slate-800/40 rounded-lg">
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={w.visible}
                      onChange={() => toggleWidgetVisibilityLocal(w.widgetId)}
                      className="h-3.5 w-3.5 text-indigo-600 border-slate-300 rounded focus:ring-indigo-500"
                    />
                    <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                      {w.config?.title || w.widgetId}
                    </span>
                  </div>
                  <div className="flex items-center gap-1">
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={idx === 0}
                      onClick={() => moveWidgetOrderLocal(idx, "up")}
                      className="p-1 h-6 w-6 text-slate-500"
                    >
                      ▲
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={idx === personalizeWidgets.length - 1}
                      onClick={() => moveWidgetOrderLocal(idx, "down")}
                      className="p-1 h-6 w-6 text-slate-500"
                    >
                      ▼
                    </Button>
                  </div>
                </div>
              ))}
            </div>
            <div className="p-4 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-2 bg-slate-50/50 dark:bg-slate-900/50">
              <Button size="sm" variant="outline" onClick={() => setShowPersonalizeModal(false)}>
                Cancel
              </Button>
              <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700" onClick={handleSavePreferences}>
                Save Preferences
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
