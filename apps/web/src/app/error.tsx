"use client"

import * as React from "react"
import { Button } from "../components/ui/Button"
import { AlertCircle } from "lucide-react"

export default function ErrorBoundary({
  error,
  reset,
}: {
  error: Error & { digest?: string }
  reset: () => void
}) {
  React.useEffect(() => {
    // Log error to console or error reporter
    console.error("ErrorBoundary caught error:", error)
  }, [error])

  return (
    <div className="flex h-screen flex-col items-center justify-center text-center p-6 bg-slate-950 text-white">
      <div className="p-3 bg-red-950/30 text-red-500 rounded-full mb-4">
        <AlertCircle className="h-10 w-10" />
      </div>
      <h2 className="text-xl font-bold tracking-tight text-white mb-2">
        An unexpected application error occurred
      </h2>
      <p className="text-sm text-slate-400 max-w-md mb-6">
        {error.message || "Something went wrong in this view. Please try reloading."}
      </p>
      <div className="flex gap-2">
        <Button onClick={reset} className="bg-indigo-600 hover:bg-indigo-700 text-white">
          Reload Application
        </Button>
        <Button variant="outline" onClick={() => window.location.href = "/dashboard"}>
          Return to Dashboard
        </Button>
      </div>
    </div>
  )
}
