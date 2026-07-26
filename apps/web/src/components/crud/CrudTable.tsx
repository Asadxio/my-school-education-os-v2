"use client"

import * as React from "react"
import { DataTable, EmptyState, ErrorState, Button } from "../ui"
import { PlusCircle } from "lucide-react"

export interface CrudColumn<T> {
  header: string
  accessor: (item: T) => React.ReactNode
  width?: string
}

export interface CrudTableProps<T> {
  /** Column definitions */
  columns: CrudColumn<T>[]
  /** Data to display */
  data: T[]
  /** True while fetching */
  isLoading?: boolean
  /** Error message from query failure */
  error?: string | null
  /** Total count for server-side pagination */
  totalCount?: number
  /** Current page (1-indexed) */
  currentPage?: number
  /** Page size */
  pageSize?: number
  /** Page change callback */
  onPageChange?: (page: number) => void
  /** Retry callback for error state */
  onRetry?: () => void
  /** Empty state label (entity type e.g. "vehicles") */
  entityName?: string
  /** Action to show in empty state */
  emptyAction?: React.ReactNode
}

/**
 * CrudTable — a generic, typed table with built-in loading, empty, and error states.
 * Wraps the design-system DataTable with CRUD-awareness.
 */
export function CrudTable<T extends object>({
  columns,
  data,
  isLoading = false,
  error,
  totalCount,
  currentPage = 1,
  pageSize = 20,
  onPageChange,
  onRetry,
  entityName = "items",
  emptyAction,
}: CrudTableProps<T>) {
  if (error) {
    return (
      <ErrorState
        title={`Failed to load ${entityName}`}
        message={error}
        onRetry={onRetry}
      />
    )
  }

  if (!isLoading && data.length === 0) {
    return (
      <EmptyState
        title={`No ${entityName} yet`}
        description={`Create your first ${entityName.slice(0, -1)} to get started.`}
        action={emptyAction}
      />
    )
  }

  return (
    <DataTable
      columns={columns}
      data={data}
      isLoading={isLoading}
      totalCount={totalCount ?? data.length}
      currentPage={currentPage}
      pageSize={pageSize}
      onPageChange={onPageChange}
    />
  )
}
