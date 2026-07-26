import * as React from "react"
import { cn } from "../../lib/utils"

export interface SelectInputProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label: string
  error?: string
  id: string
  options: { label: string; value: string }[]
  placeholder?: string
}

export const SelectInput = React.forwardRef<HTMLSelectElement, SelectInputProps>(
  ({ label, error, id, options, placeholder, className, ...props }, ref) => {
    return (
      <div className="space-y-1.5">
        <label
          htmlFor={id}
          className="block text-sm font-medium text-slate-700 dark:text-slate-300"
        >
          {label}
        </label>
        <select
          ref={ref}
          id={id}
          aria-describedby={error ? `${id}-error` : undefined}
          aria-invalid={!!error}
          className={cn(
            "w-full bg-white dark:bg-slate-800 border text-slate-900 dark:text-slate-100 py-2 px-3 rounded-md text-sm transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500",
            error
              ? "border-red-500 dark:border-red-400"
              : "border-slate-300 dark:border-slate-700",
            className
          )}
          {...props}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
        {error && (
          <p id={`${id}-error`} role="alert" className="text-xs text-red-600 dark:text-red-400">
            {error}
          </p>
        )}
      </div>
    )
  }
)
SelectInput.displayName = "SelectInput"
