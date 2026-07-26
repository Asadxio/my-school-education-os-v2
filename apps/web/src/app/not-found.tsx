"use client"

import { Button } from "../components/ui/Button"
import { AlertCircle } from "lucide-react"

export default function NotFound() {
  return (
    <div className="flex h-screen flex-col items-center justify-center text-center p-6 bg-slate-950 text-white">
      <div className="p-3 bg-indigo-950/30 text-indigo-500 rounded-full mb-4">
        <AlertCircle className="h-10 w-10" />
      </div>
      <h2 className="text-xl font-bold tracking-tight text-white mb-2">
        Page Not Found (404)
      </h2>
      <p className="text-sm text-slate-400 max-w-md mb-6">
        The requested resource or page directory could not be located in this application scope.
      </p>
      <Button onClick={() => window.location.href = "/dashboard"} className="bg-indigo-600 hover:bg-indigo-700 text-white">
        Back to Dashboard
      </Button>
    </div>
  )
}
