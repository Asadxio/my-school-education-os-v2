"use client"

import * as React from "react"
import Link from "next/link"
import { ChevronRight, Home } from "lucide-react"
import { cn } from "../../lib/utils"

export interface BreadcrumbItem {
  label: string
  href?: string
  isCurrent?: boolean
}

export interface BreadcrumbProps {
  items?: BreadcrumbItem[]
  /** If true, shows a home icon as first crumb */
  showHome?: boolean
  className?: string
}

/**
 * Breadcrumb — accessible navigation breadcrumb trail.
 *
 * Renders ARIA-compliant breadcrumb with `aria-label="Breadcrumb"` nav
 * and `aria-current="page"` on the last item.
 *
 * Usage (explicit items):
 *   <Breadcrumb items={[{label:"Dashboard",href:"/dashboard"},{label:"Students",isCurrent:true}]} />
 *
 * Auto-generated from pathname via `getBreadcrumbs()` in lib/navigation.ts.
 */
export function Breadcrumb({ items = [], showHome = true, className }: BreadcrumbProps) {
  if (items.length === 0 && !showHome) return null

  const allItems: BreadcrumbItem[] = [
    ...(showHome ? [{ label: "Home", href: "/dashboard" }] : []),
    ...items,
  ]

  return (
    <nav
      aria-label="Breadcrumb"
      className={cn("flex items-center", className)}
    >
      <ol className="flex items-center gap-1" role="list">
        {allItems.map((item, idx) => {
          const isLast = idx === allItems.length - 1
          return (
            <li key={idx} className="flex items-center gap-1">
              {idx === 0 && showHome ? (
                // Home icon
                item.href ? (
                  <Link
                    href={item.href}
                    className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors"
                    aria-label="Home"
                  >
                    <Home className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                ) : (
                  <Home className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                )
              ) : null}

              {idx > 0 && (
                <ChevronRight
                  className="h-3 w-3 text-slate-300 dark:text-slate-600 flex-shrink-0"
                  aria-hidden="true"
                />
              )}

              {isLast || !item.href ? (
                <span
                  aria-current={isLast ? "page" : undefined}
                  className={cn(
                    "text-xs font-medium",
                    isLast
                      ? "text-slate-800 dark:text-slate-200"
                      : "text-slate-500 dark:text-slate-400"
                  )}
                >
                  {idx > 0 || !showHome ? item.label : null}
                </span>
              ) : (
                <Link
                  href={item.href}
                  className="text-xs font-medium text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 transition-colors"
                >
                  {idx > 0 || !showHome ? item.label : null}
                </Link>
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
