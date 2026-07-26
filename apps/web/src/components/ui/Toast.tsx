import * as React from "react"
import { cn } from "../../lib/utils"
import { X } from "lucide-react"

export interface ToastProps extends React.HTMLAttributes<HTMLDivElement> {
  message: string
  type?: "info" | "success" | "error" | "warning"
  onClose?: () => void
}

const Toast = React.forwardRef<HTMLDivElement, ToastProps>(
  ({ className, message, type = "info", onClose, ...props }, ref) => {
    const bgClasses = {
      info: "bg-blue-50 border-blue-200 text-blue-800 dark:bg-blue-900/30 dark:border-blue-900 dark:text-blue-300",
      success: "bg-emerald-50 border-emerald-200 text-emerald-800 dark:bg-emerald-900/30 dark:border-emerald-900 dark:text-emerald-300",
      error: "bg-red-50 border-red-200 text-red-800 dark:bg-red-900/30 dark:border-red-900 dark:text-red-300",
      warning: "bg-amber-50 border-amber-200 text-amber-800 dark:bg-amber-900/30 dark:border-amber-900 dark:text-amber-300",
    }

    return (
      <div
        ref={ref}
        role="alert"
        className={cn(
          "flex items-center justify-between p-4 rounded-lg border text-sm shadow-sm transition-all",
          bgClasses[type],
          className
        )}
        {...props}
      >
        <span>{message}</span>
        {onClose && (
          <button
            onClick={onClose}
            className="ml-4 hover:opacity-75 transition-opacity focus:outline-none"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
    )
  }
)
Toast.displayName = "Toast"

export { Toast }
