"use client"

import * as React from "react"
import { SearchBar, Button } from "../ui"
import { PlusCircle, Download, Filter } from "lucide-react"

export interface CrudToolbarProps {
  /** Search callback */
  onSearch?: (q: string) => void
  /** Search placeholder */
  searchPlaceholder?: string
  /** Label for the "create" button */
  createLabel?: string
  /** Whether create is allowed (RBAC) */
  canCreate?: boolean
  /** Create button click */
  onCreate?: () => void
  /** Whether export button is shown */
  showExport?: boolean
  /** Export button click */
  onExport?: () => void
  /** Whether filter button is shown */
  showFilters?: boolean
  /** Filter button click */
  onFilterToggle?: () => void
  /** Extra action slots (right side) */
  actions?: React.ReactNode
}

/**
 * CrudToolbar — standardized toolbar above every CRUD table:
 * [SearchBar] .............. [Filters] [Export] [+ Create]
 */
export function CrudToolbar({
  onSearch,
  searchPlaceholder = "Search...",
  createLabel = "Add New",
  canCreate = true,
  onCreate,
  showExport = false,
  onExport,
  showFilters = false,
  onFilterToggle,
  actions,
}: CrudToolbarProps) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex-1 max-w-xs">
        {onSearch && (
          <SearchBar onSearch={onSearch} placeholder={searchPlaceholder} />
        )}
      </div>

      <div className="flex items-center gap-2 flex-shrink-0">
        {showFilters && (
          <Button
            size="sm"
            variant="outline"
            onClick={onFilterToggle}
            aria-label="Toggle filters"
          >
            <Filter className="mr-1.5 h-3.5 w-3.5" />
            Filters
          </Button>
        )}

        {showExport && (
          <Button
            size="sm"
            variant="outline"
            onClick={onExport}
            aria-label="Export data"
          >
            <Download className="mr-1.5 h-3.5 w-3.5" />
            Export
          </Button>
        )}

        {actions}

        {canCreate && onCreate && (
          <Button
            size="sm"
            className="bg-indigo-600 text-white hover:bg-indigo-700"
            onClick={onCreate}
          >
            <PlusCircle className="mr-1.5 h-4 w-4" />
            {createLabel}
          </Button>
        )}
      </div>
    </div>
  )
}
