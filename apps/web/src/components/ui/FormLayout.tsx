import * as React from "react"
import { cn } from "../../lib/utils"

export interface FormLayoutProps extends React.FormHTMLAttributes<HTMLFormElement> {
  title?: string
  description?: string
  actions?: React.ReactNode
}

export function FormLayout({ title, description, actions, children, className, ...props }: FormLayoutProps) {
  return (
    <form className={cn("space-y-6 max-w-2xl bg-white p-6 rounded-lg border border-slate-200 dark:border-slate-800 dark:bg-slate-900", className)} {...props}>
      {(title || description) && (
        <div className="border-b border-slate-200 dark:border-slate-800 pb-4 mb-4">
          {title && <h3 className="text-lg font-bold text-slate-900 dark:text-slate-50">{title}</h3>}
          {description && <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{description}</p>}
        </div>
      )}
      <div className="space-y-4">{children}</div>
      {actions && <div className="flex justify-end gap-2 border-t border-slate-200 dark:border-slate-800 pt-4 mt-6">{actions}</div>}
    </form>
  )
}
