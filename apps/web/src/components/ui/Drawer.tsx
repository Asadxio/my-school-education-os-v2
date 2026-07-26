import * as React from "react"
import { cn } from "../../lib/utils"

export interface DrawerProps extends React.HTMLAttributes<HTMLDivElement> {
  isOpen: boolean
  onClose: () => void
  side?: "left" | "right"
}

const Drawer = React.forwardRef<HTMLDivElement, DrawerProps>(
  ({ className, isOpen, onClose, side = "right", children, ...props }, ref) => {
    React.useEffect(() => {
      if (isOpen) {
        document.body.style.overflow = "hidden"
      }
      return () => {
        document.body.style.overflow = "unset"
      }
    }, [isOpen])

    if (!isOpen) return null

    const sideClasses = {
      left: "left-0 h-full w-80 translate-x-0 border-r",
      right: "right-0 h-full w-80 translate-x-0 border-l",
    }

    return (
      <div className="fixed inset-0 z-50 flex">
        <div
          className="fixed inset-0 bg-slate-950/40 backdrop-blur-xs transition-opacity"
          onClick={onClose}
        />
        <div
          ref={ref}
          className={cn(
            "fixed bg-white p-6 shadow-lg transition-transform dark:bg-slate-900 border-slate-200 dark:border-slate-800",
            sideClasses[side],
            className
          )}
          {...props}
        >
          {children}
        </div>
      </div>
    )
  }
)
Drawer.displayName = "Drawer"

export { Drawer }
