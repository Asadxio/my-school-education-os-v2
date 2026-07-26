import * as React from "react"
import { cn } from "../../lib/utils"
import { Button } from "./Button"
import { LucideIcon, X } from "lucide-react"

export interface ModalProps extends React.HTMLAttributes<HTMLDivElement> {
  isOpen: boolean
  onClose: () => void
  title?: string
  description?: string
  footer?: React.ReactNode
}

const Modal = React.forwardRef<HTMLDivElement, ModalProps>(
  ({ className, isOpen, onClose, title, description, footer, children, ...props }, ref) => {
    // Escape key closes modal
    React.useEffect(() => {
      const handleKeyDown = (e: KeyboardEvent) => {
        if (e.key === "Escape") {
          onClose()
        }
      }
      if (isOpen) {
        document.body.style.overflow = "hidden"
        window.addEventListener("keydown", handleKeyDown)
      }
      return () => {
        document.body.style.overflow = "unset"
        window.removeEventListener("keydown", handleKeyDown)
      }
    }, [isOpen, onClose])

    if (!isOpen) return null

    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        {/* Backdrop */}
        <div
          className="fixed inset-0 bg-slate-950/50 backdrop-blur-sm transition-opacity"
          onClick={onClose}
        />
        {/* Content Box */}
        <div
          ref={ref}
          role="dialog"
          aria-modal="true"
          className={cn(
            "relative z-10 w-full max-w-lg rounded-lg border border-slate-200 bg-white p-6 shadow-lg transition-all dark:border-slate-800 dark:bg-slate-900",
            className
          )}
          {...props}
        >
          {/* Close Button */}
          <button
            onClick={onClose}
            className="absolute right-4 top-4 rounded-sm opacity-70 transition-opacity hover:opacity-100 focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 disabled:pointer-events-none dark:text-slate-100"
          >
            <X className="h-4 w-4" />
            <span className="sr-only">Close</span>
          </button>

          {/* Header */}
          <div className="flex flex-col space-y-1.5 text-center sm:text-left mb-4">
            {title && (
              <h2 className="text-lg font-semibold leading-none tracking-tight dark:text-slate-50">
                {title}
              </h2>
            )}
            {description && (
              <p className="text-sm text-slate-500 dark:text-slate-400">
                {description}
              </p>
            )}
          </div>

          {/* Body */}
          <div className="py-2 text-slate-900 dark:text-slate-100">{children}</div>

          {/* Footer */}
          {footer && (
            <div className="flex flex-col-reverse sm:flex-row sm:justify-end sm:space-x-2 mt-6">
              {footer}
            </div>
          )}
        </div>
      </div>
    )
  }
)
Modal.displayName = "Modal"

export { Modal }
