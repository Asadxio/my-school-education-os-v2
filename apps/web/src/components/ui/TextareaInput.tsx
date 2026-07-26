import * as React from "react"
import { cn } from "../../lib/utils"

export interface TextareaInputProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string
  error?: string
  id: string
}

export const TextareaInput = React.forwardRef<HTMLTextAreaElement, TextareaInputProps>(
  ({ label, error, id, className, ...props }, ref) => {
    return (
      <div className="space-y-1.5">
        <label
          htmlFor={id}
          className="block text-sm font-medium text-slate-700 dark:text-slate-300"
        >
          {label}
        </label>
        <textarea
          ref={ref}
          id={id}
          rows={3}
          aria-describedby={error ? `${id}-error` : undefined}
          aria-invalid={!!error}
          className={cn(
            "w-full bg-white dark:bg-slate-800 border text-slate-900 dark:text-slate-100 py-2 px-3 rounded-md text-sm transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-y min-h-[80px]",
            error
              ? "border-red-500 dark:border-red-400"
              : "border-slate-300 dark:border-slate-700",
            className
          )}
          {...props}
        />
        {error && (
          <p id={`${id}-error`} role="alert" className="text-xs text-red-600 dark:text-red-400">
            {error}
          </p>
        )}
      </div>
    )
  }
)
TextareaInput.displayName = "TextareaInput"
