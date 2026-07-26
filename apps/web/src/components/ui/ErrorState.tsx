import * as React from "react"
import { cn } from "../../lib/utils"
import { AlertCircle } from "lucide-react"
import { Button } from "./Button"

export interface ErrorStateProps extends React.HTMLAttributes<HTMLDivElement> {
  title?: string
  message?: string
  onRetry?: () => void
}

export function ErrorState({ title = "Something went wrong", message = "An error occurred while loading this page.", onRetry, className, ...props }: ErrorStateProps) {
  return (
    <div className={cn("flex flex-col items-center justify-center text-center p-8 border border-red-200 bg-red-50/50 rounded-lg dark:border-red-900/30 dark:bg-red-950/10", className)} {...props}>
      <AlertCircle className="h-10 w-10 text-red-600 dark:text-red-500 mb-4" />
      <h3 className="text-lg font-semibold text-red-900 dark:text-red-400">{title}</h3>
      <p className="text-sm text-red-700 dark:text-red-400/80 mt-2 max-w-sm">{message}</p>
      {onRetry && (
        <Button variant="outline" className="mt-6 border-red-200 text-red-800 hover:bg-red-100 dark:border-red-900 dark:text-red-400" onClick={onRetry}>
          Try Again
        </Button>
      )}
    </div>
  )
}
