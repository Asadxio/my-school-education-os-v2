import * as React from "react"
import { cn } from "../../lib/utils"

export interface FilterOption {
  label: string
  value: string
}

export interface FilterField {
  name: string
  label: string
  options: FilterOption[]
}

export interface FilterPanelProps extends React.HTMLAttributes<HTMLDivElement> {
  fields: FilterField[]
  selectedFilters: Record<string, string>
  onFilterChange: (name: string, value: string) => void
}

export function FilterPanel({ fields, selectedFilters, onFilterChange, className, ...props }: FilterPanelProps) {
  return (
    <div className={cn("flex flex-wrap gap-4 items-center", className)} {...props}>
      {fields.map((field) => (
        <div key={field.name} className="flex flex-col gap-1">
          <label className="text-xs font-semibold text-slate-500 dark:text-slate-400">
            {field.label}
          </label>
          <select
            value={selectedFilters[field.name] || ""}
            onChange={(e) => onFilterChange(field.name, e.target.value)}
            className="rounded-md border border-slate-300 bg-white py-1.5 px-3 text-sm shadow-sm transition-colors focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
          >
            <option value="">All</option>
            {field.options.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      ))}
    </div>
  )
}
