"use client"

import * as React from "react"
import { useTenant } from "./TenantContext"

export interface FeatureFlags {
  admissions: boolean
  students: boolean
  finance: boolean
  lms: boolean
  library: boolean
  transport: boolean
  hostel: boolean
  inventory: boolean
  hr: boolean
  ai: boolean
  parent: boolean
  teacher: boolean
  student: boolean
  notifications: boolean
  analytics: boolean
  reports: boolean
  settings: boolean
}

export const DEFAULT_FLAGS: Record<string, FeatureFlags> = {
  // Tenant 1
  "01901300-0000-7000-8000-000000000001": {
    admissions: true,
    students: true,
    finance: true,
    lms: true,
    library: true,
    transport: true,
    hostel: true,
    inventory: true,
    hr: true,
    ai: true,
    parent: true,
    teacher: true,
    student: true,
    notifications: true,
    analytics: true,
    reports: true,
    settings: true,
  },
  // Tenant 2
  "01901300-0000-7000-8000-000000000002": {
    admissions: true,
    students: true,
    finance: true,
    lms: false, // Inactive for Engineering campus
    library: true,
    transport: true,
    hostel: false, // Day scholar only campus
    inventory: false,
    hr: true,
    ai: false,
    parent: false,
    teacher: true,
    student: true,
    notifications: true,
    analytics: true,
    reports: true,
    settings: true,
  },
}

interface FeatureFlagsContextType {
  flags: FeatureFlags
  toggleFlag: (key: keyof FeatureFlags) => void
  resetFlags: () => void
  isFeatureEnabled: (key: keyof FeatureFlags) => boolean
}

const FeatureFlagsContext = React.createContext<FeatureFlagsContextType | null>(null)

export function FeatureFlagsProvider({ children }: { children: React.ReactNode }) {
  const { tenantId } = useTenant()
  const [flags, setFlags] = React.useState<FeatureFlags>(() => {
    return DEFAULT_FLAGS[tenantId] || DEFAULT_FLAGS["01901300-0000-7000-8000-000000000001"]
  })

  React.useEffect(() => {
    const key = `feature_flags_${tenantId}`
    const saved = localStorage.getItem(key)
    if (saved) {
      try {
        setFlags(JSON.parse(saved))
      } catch {
        setFlags(DEFAULT_FLAGS[tenantId] || DEFAULT_FLAGS["01901300-0000-7000-8000-000000000001"])
      }
    } else {
      setFlags(DEFAULT_FLAGS[tenantId] || DEFAULT_FLAGS["01901300-0000-7000-8000-000000000001"])
    }
  }, [tenantId])

  const toggleFlag = (key: keyof FeatureFlags) => {
    setFlags((prev) => {
      const updated = { ...prev, [key]: !prev[key] }
      localStorage.setItem(`feature_flags_${tenantId}`, JSON.stringify(updated))
      return updated
    })
  }

  const resetFlags = () => {
    const defaults = DEFAULT_FLAGS[tenantId] || DEFAULT_FLAGS["01901300-0000-7000-8000-000000000001"]
    setFlags(defaults)
    localStorage.removeItem(`feature_flags_${tenantId}`)
  }

  const isFeatureEnabled = (key: keyof FeatureFlags): boolean => {
    return !!flags[key]
  }

  return (
    <FeatureFlagsContext.Provider value={{ flags, toggleFlag, resetFlags, isFeatureEnabled }}>
      {children}
    </FeatureFlagsContext.Provider>
  )
}

export function useFeatureFlags() {
  const context = React.useContext(FeatureFlagsContext)
  if (!context) {
    throw new Error("useFeatureFlags must be used within a FeatureFlagsProvider")
  }
  return context
}
