"use client"

import * as React from "react"
import { Button } from "./Button"
import { Download, FileText, Printer, FileSpreadsheet, ChevronDown } from "lucide-react"
import { cn } from "../../lib/utils"

export type ExportFormat = "csv" | "excel" | "pdf" | "print"

export interface ExportMenuProps {
  /** Called with selected export format */
  onExport: (format: ExportFormat) => void
  /** Formats to show (default: all) */
  formats?: ExportFormat[]
  /** True while export is processing */
  isExporting?: boolean
  className?: string
}

const FORMAT_CONFIG: Record<ExportFormat, { label: string; Icon: React.ComponentType<any> }> = {
  csv: { label: "Export as CSV", Icon: FileText as any },
  excel: { label: "Export as Excel", Icon: FileSpreadsheet as any },
  pdf: { label: "Export as PDF", Icon: FileText as any },
  print: { label: "Print Table", Icon: Printer as any },
}

/**
 * ExportMenu — dropdown for exporting table data in multiple formats.
 *
 * Usage:
 *   <ExportMenu onExport={handleExport} formats={["csv", "excel"]} />
 */
export function ExportMenu({
  onExport,
  formats = ["csv", "excel", "pdf", "print"],
  isExporting = false,
  className,
}: ExportMenuProps) {
  const [isOpen, setIsOpen] = React.useState(false)
  const menuRef = React.useRef<HTMLDivElement>(null)

  // Close on outside click
  React.useEffect(() => {
    const handleOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener("mousedown", handleOutside)
    return () => document.removeEventListener("mousedown", handleOutside)
  }, [])

  // Close on Escape
  React.useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setIsOpen(false)
    }
    document.addEventListener("keydown", handleKey)
    return () => document.removeEventListener("keydown", handleKey)
  }, [])

  return (
    <div ref={menuRef} className={cn("relative", className)}>
      <Button
        size="sm"
        variant="outline"
        disabled={isExporting}
        onClick={() => setIsOpen((prev) => !prev)}
        aria-haspopup="menu"
        aria-expanded={isOpen}
        aria-label="Export options"
      >
        <Download className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
        {isExporting ? "Exporting..." : "Export"}
        <ChevronDown
          className={cn("ml-1.5 h-3.5 w-3.5 transition-transform", isOpen && "rotate-180")}
          aria-hidden="true"
        />
      </Button>

      {isOpen && (
        <div
          role="menu"
          aria-label="Export formats"
          className="absolute right-0 z-50 mt-1 w-48 rounded-md border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-lg py-1"
        >
          {formats.map((format) => {
            const { label, Icon } = FORMAT_CONFIG[format]
            return (
              <button
                key={format}
                role="menuitem"
                type="button"
                onClick={() => {
                  setIsOpen(false)
                  onExport(format)
                }}
                className="flex w-full items-center gap-2.5 px-3 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-left"
              >
                <Icon className="h-4 w-4 text-slate-400 dark:text-slate-500" />
                {label}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
