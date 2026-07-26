"use client"

import * as React from "react"
import { WifiOff, RefreshCw, ArrowLeft } from "lucide-react"
import { Button } from "../../components/ui/Button"

export default function OfflinePage() {
  const [checking, setChecking] = React.useState(false)

  const handleRetry = () => {
    setChecking(true)
    setTimeout(() => {
      setChecking(false)
      if (navigator.onLine) {
        window.location.href = "/dashboard"
      }
    }, 1500)
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-slate-950 text-slate-100 p-6">
      <div className="max-w-md w-full text-center space-y-6">
        <div className="inline-flex p-4 rounded-full bg-red-950/30 text-red-500 border border-red-900/50 animate-pulse">
          <WifiOff className="h-12 w-12" />
        </div>
        
        <div className="space-y-2">
          <h1 className="text-3xl font-extrabold tracking-tight">You are offline</h1>
          <p className="text-slate-400 text-sm">
            It looks like you&apos;ve lost your network connection. Don&apos;t worry, My School OS supports offline mode, and your edits will sync once online.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Button
            onClick={handleRetry}
            disabled={checking}
            className="flex items-center justify-center gap-2"
          >
            <RefreshCw className={`h-4 w-4 ${checking ? "animate-spin" : ""}`} />
            {checking ? "Checking connection..." : "Retry Connection"}
          </Button>
          
          <Button
            variant="outline"
            onClick={() => window.history.back()}
            className="flex items-center justify-center gap-2"
          >
            <ArrowLeft className="h-4 w-4" />
            Go Back
          </Button>
        </div>

        <div className="border-t border-slate-900 pt-6 text-xs text-slate-500">
          My School Education OS • Enterprise Workspace Isolation
        </div>
      </div>
    </div>
  )
}
