import * as React from "react"
import { Card, CardContent } from "./Card"
import { cn } from "../../lib/utils"

export interface KPICardProps extends React.HTMLAttributes<HTMLDivElement> {
  title: string
  value: string | number
  description?: string
  icon?: React.ReactNode
  trend?: {
    value: string
    isPositive: boolean
  }
}

export function KPICard({ title, value, description, icon, trend, className, ...props }: KPICardProps) {
  return (
    <Card className={cn("overflow-hidden", className)} {...props}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between space-y-0">
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{title}</p>
          {icon && <div className="text-slate-400 dark:text-slate-500">{icon}</div>}
        </div>
        <div className="flex items-baseline space-x-2 mt-2">
          <span className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-50">{value}</span>
          {trend && (
            <span
              className={cn(
                "text-xs font-semibold px-1.5 py-0.5 rounded-full",
                trend.isPositive
                  ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/30 dark:text-emerald-400"
                  : "bg-red-50 text-red-700 dark:bg-red-950/30 dark:text-red-400"
              )}
            >
              {trend.value}
            </span>
          )}
        </div>
        {description && <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{description}</p>}
      </CardContent>
    </Card>
  )
}
