"use client"

import * as React from "react"
import { Button } from "../ui"
import { Edit, Trash2, Eye, MoreHorizontal } from "lucide-react"

export interface CrudActionsProps {
  /** Called when Edit is clicked */
  onEdit?: () => void
  /** Called when Delete is clicked */
  onDelete?: () => void
  /** Called when View is clicked */
  onView?: () => void
  /** Whether edit is allowed (RBAC) */
  canEdit?: boolean
  /** Whether delete is allowed (RBAC) */
  canDelete?: boolean
  /** Whether view is allowed (RBAC) */
  canView?: boolean
}

/**
 * CrudActions — standardized row action buttons for CRUD tables.
 * Respects RBAC permissions to show/hide individual actions.
 *
 * Usage:
 *   <CrudActions onEdit={...} onDelete={...} canDelete={user.isAdmin} />
 */
export function CrudActions({
  onEdit,
  onDelete,
  onView,
  canEdit = true,
  canDelete = true,
  canView = true,
}: CrudActionsProps) {
  return (
    <div className="flex items-center gap-1.5" role="group" aria-label="Row actions">
      {canView && onView && (
        <Button
          size="sm"
          variant="ghost"
          onClick={(e) => { e.stopPropagation(); onView() }}
          aria-label="View details"
          title="View"
        >
          <Eye className="h-3.5 w-3.5 text-slate-500 dark:text-slate-400" />
        </Button>
      )}

      {canEdit && onEdit && (
        <Button
          size="sm"
          variant="outline"
          onClick={(e) => { e.stopPropagation(); onEdit() }}
          aria-label="Edit"
          title="Edit"
        >
          <Edit className="h-3.5 w-3.5 text-slate-600 dark:text-slate-400" />
        </Button>
      )}

      {canDelete && onDelete && (
        <Button
          size="sm"
          variant="secondary"
          onClick={(e) => { e.stopPropagation(); onDelete() }}
          aria-label="Delete"
          title="Delete"
          className="text-red-500 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/30"
        >
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      )}
    </div>
  )
}
