"use client"

import * as React from "react"
import { WifiOff } from "lucide-react"

/**
 * OfflineBanner — displays a fixed top-of-screen banner when the browser
 * detects a loss of network connectivity. Automatically hides when back online.
 */
export function OfflineBanner() {
  const [isOffline, setIsOffline] = React.useState(false)

  React.useEffect(() => {
    const handleOffline = () => setIsOffline(true)
    const handleOnline = () => setIsOffline(false)

    // Set initial state
    setIsOffline(!navigator.onLine)

    window.addEventListener("offline", handleOffline)
    window.addEventListener("online", handleOnline)

    return () => {
      window.removeEventListener("offline", handleOffline)
      window.removeEventListener("online", handleOnline)
    }
  }, [])

  if (!isOffline) return null

  return (
    <div
      role="alert"
      aria-live="assertive"
      className="fixed top-0 left-0 right-0 z-[100] flex items-center justify-center gap-2 bg-amber-500 text-amber-950 py-2 px-4 text-sm font-medium shadow-lg"
    >
      <WifiOff className="h-4 w-4 flex-shrink-0" aria-hidden="true" />
      <span>You are offline. Changes will not be saved until you reconnect.</span>
    </div>
  )
}
