"use client"

import { Spinner } from "../components/ui/Spinner"

export default function Loading() {
  return (
    <div className="flex h-screen w-full items-center justify-center bg-slate-950 text-white">
      <div className="text-center space-y-4">
        <Spinner size="lg" className="mx-auto" />
        <p className="text-sm font-semibold text-slate-400">Loading module resource...</p>
      </div>
    </div>
  )
}
