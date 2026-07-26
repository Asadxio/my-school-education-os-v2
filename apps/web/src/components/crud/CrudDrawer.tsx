"use client"

import * as React from "react"
import { Drawer, Button } from "../ui"
import { X } from "lucide-react"

export interface CrudDrawerProps {
  /** Controlled open state */
  isOpen: boolean
  /** Close callback */
  onClose: () => void
  /** Drawer title */
  title: string
  /** Optional subtitle */
  description?: string
  /** Form content */
  children: React.ReactNode
  /** Submit button label */
  submitLabel?: string
  /** True when submit is loading */
  isSubmitting?: boolean
  /** Submit handler — called when submit button clicked */
  onSubmit?: (e: React.FormEvent) => void
  /** Whether to show the default footer (submit + cancel) */
  showFooter?: boolean
}

/**
 * CrudDrawer — standardized slide-in form panel for CRUD operations.
 *
 * Usage:
 *   <CrudDrawer isOpen={isOpen} onClose={close} title="Add Vehicle" onSubmit={handleCreate}>
 *     <Input ... />
 *   </CrudDrawer>
 */
export function CrudDrawer({
  isOpen,
  onClose,
  title,
  description,
  children,
  submitLabel = "Save",
  isSubmitting = false,
  onSubmit,
  showFooter = true,
}: CrudDrawerProps) {
  return (
    <Drawer isOpen={isOpen} onClose={onClose} title={title}>
      <form
        onSubmit={onSubmit ?? ((e) => e.preventDefault())}
        className="flex flex-col h-full"
        noValidate
      >
        {description && (
          <p className="text-sm text-slate-500 dark:text-slate-400 mb-4 -mt-1">{description}</p>
        )}

        <div className="flex-1 space-y-4 pb-2">{children}</div>

        {showFooter && (
          <div className="flex gap-2 pt-4 border-t border-slate-200 dark:border-slate-800">
            <Button
              type="submit"
              disabled={isSubmitting}
              className="bg-indigo-600 text-white hover:bg-indigo-700 flex-1"
            >
              {isSubmitting ? "Saving..." : submitLabel}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              aria-label="Cancel and close"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        )}
      </form>
    </Drawer>
  )
}
