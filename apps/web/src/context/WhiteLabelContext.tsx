"use client"

import * as React from "react"
import { useTenant } from "./TenantContext"

export interface BrandingConfig {
  appName: string
  shortName: string
  logoUrl: string
  faviconUrl: string
  primaryColor: string
  secondaryColor: string
  typography: "sans" | "serif" | "mono"
  splashScreenUrl: string
  loginBgUrl: string
  supportEmail: string
  supportPhone: string
  website: string
  footerText: string
}

export const DEFAULT_BRANDING: Record<string, BrandingConfig> = {
  // Tenant 1
  "01901300-0000-7000-8000-000000000001": {
    appName: "Greenwood Global Academics",
    shortName: "Greenwood",
    logoUrl: "/assets/greenwood_logo.svg",
    faviconUrl: "/favicon.ico",
    primaryColor: "#4f46e5", // Indigo
    secondaryColor: "#0ea5e9", // Sky
    typography: "sans",
    splashScreenUrl: "",
    loginBgUrl: "",
    supportEmail: "support@greenwood.edu",
    supportPhone: "+1 (555) 0199",
    website: "https://greenwood.edu",
    footerText: "© 2026 Greenwood Global Academics. Powered by My School OS.",
  },
  // Tenant 2
  "01901300-0000-7000-8000-000000000002": {
    appName: "Apex Engineering Institute",
    shortName: "Apex",
    logoUrl: "/assets/apex_logo.svg",
    faviconUrl: "/favicon.ico",
    primaryColor: "#0f766e", // Teal
    secondaryColor: "#f59e0b", // Amber
    typography: "sans",
    splashScreenUrl: "",
    loginBgUrl: "",
    supportEmail: "info@apex.edu",
    supportPhone: "+1 (555) 0244",
    website: "https://apex.edu",
    footerText: "© 2026 Apex Engineering Campus. Managed via My School OS.",
  },
}

interface WhiteLabelContextType {
  branding: BrandingConfig
  updateBranding: (newBranding: Partial<BrandingConfig>) => void
  resetBranding: () => void
  exportBranding: () => string
  importBranding: (jsonString: string) => boolean
}

const WhiteLabelContext = React.createContext<WhiteLabelContextType | null>(null)

export function WhiteLabelProvider({ children }: { children: React.ReactNode }) {
  const { tenantId } = useTenant()
  const [branding, setBranding] = React.useState<BrandingConfig>(() => {
    return DEFAULT_BRANDING[tenantId] || DEFAULT_BRANDING["01901300-0000-7000-8000-000000000001"]
  })

  // Whenever tenant changes, load tenant specific branding config from localStorage or fallback to defaults
  React.useEffect(() => {
    const tenantKey = `branding_config_${tenantId}`
    const saved = localStorage.getItem(tenantKey)
    if (saved) {
      try {
        setBranding(JSON.parse(saved))
      } catch {
        setBranding(DEFAULT_BRANDING[tenantId] || DEFAULT_BRANDING["01901300-0000-7000-8000-000000000001"])
      }
    } else {
      setBranding(DEFAULT_BRANDING[tenantId] || DEFAULT_BRANDING["01901300-0000-7000-8000-000000000001"])
    }
  }, [tenantId])

  // Inject colors into document root dynamically
  React.useEffect(() => {
    const root = document.documentElement
    root.style.setProperty("--brand-primary", branding.primaryColor)
    root.style.setProperty("--brand-secondary", branding.secondaryColor)
    
    // Inject fonts class
    root.classList.remove("font-sans", "font-serif", "font-mono")
    if (branding.typography === "serif") {
      root.classList.add("font-serif")
    } else if (branding.typography === "mono") {
      root.classList.add("font-mono")
    } else {
      root.classList.add("font-sans")
    }
  }, [branding])

  const updateBranding = (newBranding: Partial<BrandingConfig>) => {
    setBranding((prev) => {
      const updated = { ...prev, ...newBranding }
      localStorage.setItem(`branding_config_${tenantId}`, JSON.stringify(updated))
      return updated
    })
  }

  const resetBranding = () => {
    const defaults = DEFAULT_BRANDING[tenantId] || DEFAULT_BRANDING["01901300-0000-7000-8000-000000000001"]
    setBranding(defaults)
    localStorage.removeItem(`branding_config_${tenantId}`)
  }

  const exportBranding = () => {
    return JSON.stringify(branding, null, 2)
  }

  const importBranding = (jsonString: string): boolean => {
    try {
      const parsed = JSON.parse(jsonString)
      // Basic validation
      if (typeof parsed.appName === "string" && typeof parsed.primaryColor === "string") {
        setBranding(parsed)
        localStorage.setItem(`branding_config_${tenantId}`, JSON.stringify(parsed))
        return true
      }
      return false
    } catch {
      return false
    }
  }

  return (
    <WhiteLabelContext.Provider
      value={{
        branding,
        updateBranding,
        resetBranding,
        exportBranding,
        importBranding,
      }}
    >
      {children}
    </WhiteLabelContext.Provider>
  )
}

export function useWhiteLabel() {
  const context = React.useContext(WhiteLabelContext)
  if (!context) {
    throw new Error("useWhiteLabel must be used within a WhiteLabelProvider")
  }
  return context
}
