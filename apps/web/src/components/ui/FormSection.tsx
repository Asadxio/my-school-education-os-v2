"use client"

import * as React from "react"
import { cn } from "../../lib/utils"

export interface FormSectionProps {
  /** Section heading */
  title: string
  /** Optional subtitle */
  description?: string
  /** Form fields content */
  children: React.ReactNode
  className?: string
}

/**
 * FormSection — visually groups related form fields with a heading and separator.
 *
 * Usage:
 *   <FormSection title="Personal Information" description="Basic identity fields">
 *     <Input ... />
 *     <Input ... />
 *   </FormSection>
 */
export function FormSection({ title, description, children, className }: FormSectionProps) {
  return (
    <fieldset className={cn("space-y-4", className)}>
      <div className="border-b border-slate-200 dark:border-slate-800 pb-2">
        <legend className="text-sm font-semibold text-slate-800 dark:text-slate-200">
          {title}
        </legend>
        {description && (
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{description}</p>
        )}
      </div>
      <div className="space-y-3">{children}</div>
    </fieldset>
  )
}
