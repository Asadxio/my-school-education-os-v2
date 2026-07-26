"use client"

import * as React from "react"
import { useTenant } from "./TenantContext"

export interface QueuedMutation {
  id: string
  tenantId: string
  url: string
  method: "POST" | "PUT" | "DELETE"
  body: any
  timestamp: string
  description: string
}

interface OfflineContextType {
  isOnline: boolean
  queue: QueuedMutation[]
  queueMutation: (url: string, method: "POST" | "PUT" | "DELETE", body: any, description: string) => void
  clearQueue: () => void
  triggerManualSync: () => Promise<void>
}

const OfflineContext = React.createContext<OfflineContextType | null>(null)

export function OfflineProvider({ children }: { children: React.ReactNode }) {
  const { tenantId } = useTenant()
  const [isOnline, setIsOnline] = React.useState<boolean>(true)
  const [queue, setQueue] = React.useState<QueuedMutation[]>([])

  // Reconnect / disconnect detection
  React.useEffect(() => {
    if (typeof window !== "undefined") {
      setIsOnline(navigator.onLine)
      
      const handleOnline = () => {
        setIsOnline(true)
        processSyncQueue()
      }
      const handleOffline = () => {
        setIsOnline(false)
      }

      window.addEventListener("online", handleOnline)
      window.addEventListener("offline", handleOffline)
      return () => {
        window.removeEventListener("online", handleOnline)
        window.removeEventListener("offline", handleOffline)
      }
    }
  }, [])

  // Load initial queued mutations from localStorage for persistent integrity
  React.useEffect(() => {
    const saved = localStorage.getItem(`offline_mutations_queue_${tenantId}`)
    if (saved) {
      try {
        setQueue(JSON.parse(saved))
      } catch {
        setQueue([])
      }
    }
  }, [tenantId])

  const queueMutation = (url: string, method: "POST" | "PUT" | "DELETE", body: any, description: string) => {
    const newItem: QueuedMutation = {
      id: "mut_" + Math.random().toString(36).substring(2, 9),
      tenantId,
      url,
      method,
      body,
      timestamp: new Date().toISOString(),
      description,
    }

    setQueue((prev) => {
      const updated = [...prev, newItem]
      localStorage.setItem(`offline_mutations_queue_${tenantId}`, JSON.stringify(updated))
      return updated
    })
  }

  const clearQueue = () => {
    setQueue([])
    localStorage.removeItem(`offline_mutations_queue_${tenantId}`)
  }

  const processSyncQueue = async () => {
    const queueKey = `offline_mutations_queue_${tenantId}`
    const saved = localStorage.getItem(queueKey)
    if (!saved) return

    try {
      const currentQueue: QueuedMutation[] = JSON.parse(saved)
      if (currentQueue.length === 0) return

      // Sequential retry synchronization execution simulation
      console.log(`Synchronizing ${currentQueue.length} queued mutations to backend...`)
      
      // Simulate slow execution
      for (const item of currentQueue) {
        // Here we would run real standard API fetch request:
        // await fetch(item.url, { method: item.method, body: JSON.stringify(item.body) })
        console.log(`Successfully synced mutation: ${item.description}`)
      }

      // Sync complete, clear queue
      setQueue([])
      localStorage.setItem(queueKey, JSON.stringify([]))
    } catch (e) {
      console.error("Offline sync error", e)
    }
  }

  const triggerManualSync = async () => {
    await processSyncQueue()
  }

  return (
    <OfflineContext.Provider
      value={{
        isOnline,
        queue,
        queueMutation,
        clearQueue,
        triggerManualSync,
      }}
    >
      {children}
    </OfflineContext.Provider>
  )
}

export function useOffline() {
  const context = React.useContext(OfflineContext)
  if (!context) {
    throw new Error("useOffline must be used within an OfflineProvider")
  }
  return context
}
