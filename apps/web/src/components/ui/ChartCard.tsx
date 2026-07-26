"use client"

import * as React from "react"
import { Card, CardContent, CardHeader, CardTitle } from "./Card"
import { Skeleton } from "./Skeleton"
import { cn } from "../../lib/utils"

export interface ChartCardProps {
  title: string
  description?: string
  /** Chart height in px */
  chartHeight?: number
  /** True while fetching data */
  isLoading?: boolean
  children: React.ReactNode
  className?: string
  actions?: React.ReactNode
}

/**
 * ChartCard — wrapper card for chart components.
 *
 * Provides consistent title, subtitle, loading skeleton, and responsive height.
 *
 * Usage:
 *   <ChartCard title="Enrollment Trend" isLoading={isLoading}>
 *     <BarChart data={...} />
 *   </ChartCard>
 */
export function ChartCard({
  title,
  description,
  chartHeight = 240,
  isLoading = false,
  children,
  className,
  actions,
}: ChartCardProps) {
  return (
    <Card className={cn("bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800", className)}>
      <CardHeader className="flex flex-row items-start justify-between pb-2">
        <div>
          <CardTitle className="text-base font-semibold">{title}</CardTitle>
          {description && (
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{description}</p>
          )}
        </div>
        {actions && <div className="flex-shrink-0">{actions}</div>}
      </CardHeader>

      <CardContent>
        {isLoading ? (
          <div
            className="w-full rounded-md"
            style={{ height: chartHeight }}
            aria-busy="true"
            aria-label="Loading chart"
          >
            <Skeleton className="h-full w-full rounded-md" />
          </div>
        ) : (
          <div style={{ height: chartHeight }}>{children}</div>
        )}
      </CardContent>
    </Card>
  )
}
