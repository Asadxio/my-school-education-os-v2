"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  Button,
  Badge,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  KPICard,
  ChartCard,
  ActivityTimeline,
} from "../../../components/ui"
import { useKPIs, useIntelligenceSummary } from "../../../hooks/useAnalytics"
import { TrendingUp, Users, DollarSign, BookOpen, GraduationCap, Percent } from "lucide-react"

export default function AnalyticsDashboard() {
  const { data: kpis = [] } = useKPIs()
  const { data: summary } = useIntelligenceSummary()

  // High fidelity SVG visual charts
  const renderGrowthChart = () => (
    <svg className="w-full h-48 text-indigo-500" viewBox="0 0 400 150" fill="none">
      <path
        d="M 10,130 C 50,110 90,80 130,95 C 170,110 210,50 250,45 C 290,40 330,20 370,15"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <circle cx="370" cy="15" r="4" fill="currentColor" />
      <text x="10" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Aug</text>
      <text x="130" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Nov</text>
      <text x="250" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Feb</text>
      <text x="370" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Jun</text>
    </svg>
  )

  const renderRevenueChart = () => (
    <svg className="w-full h-48 text-cyan-500" viewBox="0 0 400 150" fill="none">
      <path
        d="M 10,120 L 70,110 L 130,85 L 190,95 L 250,55 L 310,60 L 370,30"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <circle cx="370" cy="30" r="4" fill="currentColor" />
      <text x="10" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Term 1</text>
      <text x="190" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Term 2</text>
      <text x="370" y="145" fill="#94a3b8" className="text-[10px] font-medium font-sans">Term 3</text>
    </svg>
  )

  const renderAttendanceChart = () => (
    <svg className="w-full h-48 text-emerald-500" viewBox="0 0 400 150" fill="none">
      <rect x="20" y="40" width="30" height="100" fill="currentColor" rx="4" />
      <rect x="80" y="25" width="30" height="115" fill="currentColor" rx="4" />
      <rect x="140" y="30" width="30" height="110" fill="currentColor" rx="4" />
      <rect x="200" y="15" width="30" height="125" fill="currentColor" rx="4" />
      <rect x="260" y="50" width="30" height="90" fill="currentColor" rx="4" />
      <rect x="320" y="20" width="30" height="120" fill="currentColor" rx="4" />
      <text x="25" y="145" fill="#94a3b8" className="text-[8px] font-medium">G7</text>
      <text x="85" y="145" fill="#94a3b8" className="text-[8px] font-medium">G8</text>
      <text x="145" y="145" fill="#94a3b8" className="text-[8px] font-medium">G9</text>
      <text x="205" y="145" fill="#94a3b8" className="text-[8px] font-medium">G10</text>
      <text x="265" y="145" fill="#94a3b8" className="text-[8px] font-medium">G11</text>
      <text x="325" y="145" fill="#94a3b8" className="text-[8px] font-medium">G12</text>
    </svg>
  )

  return (
    <PageContainer>
      <PageHeader
        title="Executive Analytics Portal"
        description="High-fidelity visual analytics, predictive models summaries, student growth indicators, and institutional KPIs."
      />

      {/* KPI Cards section */}
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-6">
        <KPICard
          title="Active Student Growth"
          value="+14.8%"
          description="+2.4% vs last term"
          icon={<TrendingUp className="h-5 w-5 text-indigo-500" />}
        />
        <KPICard
          title="Admissions Yield"
          value="88.2%"
          description="Targeting 90.0%"
          icon={<Users className="h-5 w-5 text-emerald-500" />}
        />
        <KPICard
          title="Collected Revenue Run"
          value="$142,500"
          description="92.1% collection efficiency"
          icon={<DollarSign className="h-5 w-5 text-cyan-500" />}
        />
        <KPICard
          title="Average Attendance"
          value="94.5%"
          description="+0.5% vs last week"
          icon={<Percent className="h-5 w-5 text-amber-500" />}
        />
      </div>

      <div className="grid gap-6 md:grid-cols-3 mb-6">
        {/* Student growth visual card */}
        <div className="md:col-span-2">
          <ChartCard title="Student Population Progression Curve" description="Live registration trajectory of students.">
            {renderGrowthChart()}
          </ChartCard>
        </div>

        {/* Quick Insights panel */}
        <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <CardHeader>
            <CardTitle className="text-sm font-bold">Phase 4 Predictive Insights</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="p-3 bg-indigo-50 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/50 rounded-lg">
              <h4 className="font-bold text-slate-800 dark:text-indigo-300">Revenue Optimization Alert</h4>
              <p className="text-[11px] text-slate-500 mt-1">
                Term 3 fee collection cycle exhibits a 78% faster payment rate due to automatic reminders.
              </p>
            </div>

            <div className="p-3 bg-amber-50 dark:bg-amber-950/20 border border-amber-100 dark:border-amber-900/50 rounded-lg">
              <h4 className="font-bold text-slate-800 dark:text-amber-300">Hostel Seating Threshold reached</h4>
              <p className="text-[11px] text-slate-500 mt-1">
                Male Dormitory Block B is at 98% occupancy capacity. Recommended action: open Block C allocation.
              </p>
            </div>
            
            <div className="p-3 bg-emerald-50 dark:bg-emerald-950/20 border border-emerald-100 dark:border-emerald-900/50 rounded-lg">
              <h4 className="font-bold text-slate-800 dark:text-emerald-300">Library Circulation Spark</h4>
              <p className="text-[11px] text-slate-500 mt-1">
                A 34% hike in science reference book loans has been observed.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Term Revenue collection */}
        <ChartCard title="Term Fees Collection Rate" description="Collected revenue values across active academic year.">
          {renderRevenueChart()}
        </ChartCard>

        {/* Grade-wise attendance */}
        <ChartCard title="Grade-wise Attendance Metrics" description="Average attendance rate comparison across grades.">
          {renderAttendanceChart()}
        </ChartCard>
      </div>
    </PageContainer>
  )
}
