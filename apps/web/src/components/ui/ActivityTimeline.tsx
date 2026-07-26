"use client"

import * as React from "react"
import { cn } from "../../lib/utils"

export interface ActivityEvent {
  id: string
  title: string
  description?: string
  timestamp: string
  type?: "info" | "success" | "warning" | "error"
  icon?: React.ReactNode
}

export interface ActivityTimelineProps {
  events: ActivityEvent[]
  className?: string
  /** Max events to show (undefined = show all) */
  maxEvents?: number
  /** Loading skeleton */
  isLoading?: boolean
}

const TYPE_COLORS: Record<string, string> = {
  info: "bg-indigo-100 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400",
  success: "bg-emerald-100 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400",
  warning: "bg-amber-100 dark:bg-amber-950/40 text-amber-600 dark:text-amber-400",
  error: "bg-red-100 dark:bg-red-950/40 text-red-600 dark:text-red-400",
}

/**
 * ActivityTimeline — vertical timeline of system events.
 *
 * Usage:
 *   <ActivityTimeline events={activityFeed} maxEvents={5} />
 */
export function ActivityTimeline({
  events,
  className,
  maxEvents,
  isLoading = false,
}: ActivityTimelineProps) {
  const visible = maxEvents ? events.slice(0, maxEvents) : events

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)} aria-busy="true" aria-label="Loading activity">
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="flex gap-3 animate-pulse">
            <div className="h-8 w-8 rounded-full bg-slate-200 dark:bg-slate-800 flex-shrink-0" />
            <div className="flex-1 space-y-1.5 pt-1">
              <div className="h-3 rounded bg-slate-200 dark:bg-slate-800 w-3/4" />
              <div className="h-3 rounded bg-slate-200 dark:bg-slate-800 w-1/2" />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (visible.length === 0) {
    return (
      <p className="text-sm text-slate-500 dark:text-slate-400 text-center py-4">
        No recent activity.
      </p>
    )
  }

  return (
    <ol className={cn("space-y-4", className)} aria-label="Activity feed">
      {visible.map((event, idx) => {
        const colorClass = TYPE_COLORS[event.type ?? "info"]
        return (
          <li key={event.id} className="flex gap-3">
            {/* Icon bubble */}
            <div
              className={cn(
                "flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full text-xs font-bold",
                colorClass
              )}
              aria-hidden="true"
            >
              {event.icon ?? (idx + 1)}
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0 pt-0.5">
              <p className="text-sm font-semibold text-slate-800 dark:text-slate-200 leading-snug">
                {event.title}
              </p>
              {event.description && (
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 truncate">
                  {event.description}
                </p>
              )}
              <time
                dateTime={event.timestamp}
                className="text-[10px] text-slate-400 dark:text-slate-500 mt-1 block"
              >
                {event.timestamp}
              </time>
            </div>
          </li>
        )
      })}
    </ol>
  )
}
