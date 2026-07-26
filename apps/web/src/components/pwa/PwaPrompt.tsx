"use client"

import * as React from "react"
import { Download, RefreshCw, X } from "lucide-react"
import { Button } from "../ui/Button"

export function PwaPrompt() {
  const [deferredPrompt, setDeferredPrompt] = React.useState<any>(null)
  const [showInstallBtn, setShowInstallBtn] = React.useState(false)
  const [updateAvailable, setUpdateAvailable] = React.useState(false)

  React.useEffect(() => {
    if (typeof window === "undefined") return

    // Register service worker if supported
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").then((reg) => {
        reg.addEventListener("updatefound", () => {
          const newWorker = reg.installing
          newWorker?.addEventListener("statechange", () => {
            if (newWorker.state === "installed" && navigator.serviceWorker.controller) {
              setUpdateAvailable(true)
            }
          })
        })
      })
    }

    // Install prompt interception
    const handleBeforePrompt = (e: Event) => {
      e.preventDefault()
      setDeferredPrompt(e)
      setShowInstallBtn(true)
    }

    window.addEventListener("beforeinstallprompt", handleBeforePrompt)

    return () => {
      window.removeEventListener("beforeinstallprompt", handleBeforePrompt)
    }
  }, [])

  const handleInstallClick = async () => {
    if (!deferredPrompt) return
    deferredPrompt.prompt()
    const { outcome } = await deferredPrompt.userChoice
    console.log(`PWA install prompt completed with outcome: ${outcome}`)
    setDeferredPrompt(null)
    setShowInstallBtn(false)
  }

  const handleUpdateReload = () => {
    window.location.reload()
  }

  if (!showInstallBtn && !updateAvailable) return null

  return (
    <div className="fixed bottom-6 right-6 z-50 max-w-sm w-full bg-slate-900 border border-slate-800 text-slate-100 rounded-lg shadow-2xl p-4 flex flex-col gap-3 animate-bounce">
      <div className="flex items-start justify-between">
        <div>
          <h4 className="font-bold text-sm">
            {updateAvailable ? "System Update Available" : "Install School OS Web App"}
          </h4>
          <p className="text-xs text-slate-400 mt-1">
            {updateAvailable
              ? "A newer version of My School OS is ready. Click to refresh."
              : "Install My School OS directly on your device desktop for faster load and offline workflow access."}
          </p>
        </div>
        <button
          onClick={() => {
            setShowInstallBtn(false)
            setUpdateAvailable(false)
          }}
          className="text-slate-400 hover:text-slate-200"
          aria-label="Dismiss alert"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex justify-end gap-2 text-xs">
        {updateAvailable ? (
          <Button size="sm" onClick={handleUpdateReload} className="flex items-center gap-1.5">
            <RefreshCw className="h-3.5 w-3.5" />
            Reload Now
          </Button>
        ) : (
          <Button size="sm" onClick={handleInstallClick} className="flex items-center gap-1.5">
            <Download className="h-3.5 w-3.5" />
            Install App
          </Button>
        )}
      </div>
    </div>
  )
}
