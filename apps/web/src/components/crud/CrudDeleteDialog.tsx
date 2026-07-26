"use client"

import * as React from "react"
import { ConfirmDialog } from "../ui"

export interface CrudDeleteDialogProps {
  isOpen: boolean
  onClose: () => void
  /** Called when user confirms deletion */
  onConfirm: () => void
  /** True while the delete mutation is in flight */
  isDeleting?: boolean
  /** Entity type for message, e.g. "vehicle" */
  entityName?: string
  /** Specific entity label, e.g. "Route 42-B" */
  entityLabel?: string
}

/**
 * CrudDeleteDialog — standardized delete confirmation modal.
 *
 * Usage:
 *   <CrudDeleteDialog
 *     isOpen={deleteOpen}
 *     onClose={() => setDeleteOpen(false)}
 *     onConfirm={handleDelete}
 *     entityName="vehicle"
 *     entityLabel={selected?.license_plate}
 *   />
 */
export function CrudDeleteDialog({
  isOpen,
  onClose,
  onConfirm,
  isDeleting = false,
  entityName = "item",
  entityLabel,
}: CrudDeleteDialogProps) {
  const title = `Delete ${entityName}`
  const message = entityLabel
    ? `Are you sure you want to delete "${entityLabel}"? This action cannot be undone.`
    : `Are you sure you want to delete this ${entityName}? This action cannot be undone.`

  return (
    <ConfirmDialog
      isOpen={isOpen}
      onClose={onClose}
      onConfirm={onConfirm}
      title={title}
      message={message}
      confirmText={isDeleting ? "Deleting..." : "Delete"}
    />
  )
}
