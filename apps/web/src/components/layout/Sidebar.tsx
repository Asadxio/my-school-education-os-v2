"use client"

import * as React from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { useAuth } from "../../context/AuthContext"
import { useWhiteLabel } from "../../context/WhiteLabelContext"
import { useFeatureFlags, FeatureFlags } from "../../context/FeatureFlagContext"
import { useI18n, Locale } from "../../context/I18nContext"
import { cn } from "../../lib/utils"
import {
  GraduationCap,
  Users,
  Award,
  BookOpen,
  Receipt,
  Calendar,
  Briefcase,
  Package,
  Home,
  Bus,
  BarChart3,
  Settings,
  ChevronLeft,
  ChevronRight,
  Wifi,
  WifiOff,
  Building2,
  LucideIcon,
  MessageSquare,
  Bell,
  Globe,
} from "lucide-react"

interface NavItem {
  labelKey: "dashboard" | "admissions" | "students" | "finance" | "library" | "hostel" | "transport" | "calendar" | "settings"
  labelFallback: string
  href: string
  icon: LucideIcon
  allowedRoles: string[]
  flagKey?: keyof FeatureFlags
}

const NAV_ITEMS: NavItem[] = [
  { labelKey: "dashboard", labelFallback: "Dashboard", href: "/dashboard", icon: Home, allowedRoles: ["superadmin", "schoolowner", "principal", "teacher", "student", "parent"] },
  { labelKey: "admissions", labelFallback: "Admissions", href: "/app/admissions", icon: GraduationCap, allowedRoles: ["superadmin", "schoolowner", "principal"], flagKey: "admissions" },
  { labelKey: "students", labelFallback: "Students", href: "/app/student", icon: Users, allowedRoles: ["superadmin", "schoolowner", "principal", "teacher"], flagKey: "students" },
  { labelKey: "finance", labelFallback: "Finance", href: "/app/finance", icon: Receipt, allowedRoles: ["superadmin", "schoolowner", "principal"], flagKey: "finance" },
  { labelKey: "library", labelFallback: "Library", href: "/app/library", icon: BookOpen, allowedRoles: ["superadmin", "schoolowner", "principal", "teacher", "student"], flagKey: "library" },
  { labelKey: "hostel", labelFallback: "Hostel", href: "/app/hostel", icon: Home, allowedRoles: ["superadmin", "schoolowner", "principal", "student"], flagKey: "hostel" },
  { labelKey: "transport", labelFallback: "Transport", href: "/app/transport", icon: Bus, allowedRoles: ["superadmin", "schoolowner", "principal", "student"], flagKey: "transport" },
  { labelKey: "calendar", labelFallback: "Calendar", href: "/app/calendar", icon: Calendar, allowedRoles: ["superadmin", "schoolowner", "principal", "teacher", "student", "parent"], flagKey: "settings" },
  { labelKey: "settings", labelFallback: "Settings", href: "/app/settings", icon: Settings, allowedRoles: ["superadmin", "schoolowner"], flagKey: "settings" },
]

export function Sidebar() {
  const pathname = usePathname()
  const { user, tenants, activeTenantId, switchTenant } = useAuth()
  const { branding } = useWhiteLabel()
  const { flags } = useFeatureFlags()
  const { locale, setLocale, t, isRtl } = useI18n()
  const [isCollapsed, setIsCollapsed] = React.useState(false)
  const [isOnline, setIsOnline] = React.useState(true)

  React.useEffect(() => {
    const handleOnline = () => setIsOnline(true)
    const handleOffline = () => setIsOnline(false)
    window.addEventListener("online", handleOnline)
    window.addEventListener("offline", handleOffline)
    setIsOnline(navigator.onLine)
    return () => {
      window.removeEventListener("online", handleOnline)
      window.removeEventListener("offline", handleOffline)
    }
  }, [])

  const filteredNavItems = NAV_ITEMS.filter((item) => {
    if (!user) return false
    
    // Check permission rules
    const hasRole = user.role === "superadmin" || item.allowedRoles.includes(user.role)
    if (!hasRole) return false

    // Check Feature Flag status
    if (item.flagKey && !flags[item.flagKey]) {
      return false
    }

    return true
  })

  return (
    <aside
      className={cn(
        "flex flex-col bg-slate-900 text-slate-100 transition-all duration-300 border-r border-slate-800",
        isCollapsed ? "w-16" : "w-64"
      )}
      dir={isRtl ? "rtl" : "ltr"}
    >
      {/* Header / Logo */}
      <div className="flex items-center justify-between p-4 border-b border-slate-800 h-16">
        {!isCollapsed && (
          <div className="flex items-center space-x-2 space-x-reverse">
            {branding.logoUrl ? (
              <img src={branding.logoUrl} alt="Logo" className="h-6 w-6 object-contain" onError={(e) => {
                // fallback
                e.currentTarget.style.display = "none"
              }} />
            ) : (
              <Building2 className="h-6 w-6 text-indigo-400" />
            )}
            <span className="font-bold text-sm tracking-tight bg-gradient-to-r from-indigo-400 to-cyan-400 bg-clip-text text-transparent">
              {branding.shortName || "Education OS"}
            </span>
          </div>
        )}
        {isCollapsed && <Building2 className="h-6 w-6 text-indigo-400 mx-auto" />}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="p-1.5 rounded-lg hover:bg-slate-800 transition-colors hidden md:block"
        >
          {isCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Tenant Switcher & Language Switcher */}
      {!isCollapsed && (
        <div className="p-4 border-b border-slate-800 space-y-3">
          {tenants.length > 0 && (
            <div>
              <label className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">
                {t("status") === "Status" ? "School Tenant" : "المدرسة"}
              </label>
              <select
                value={activeTenantId}
                onChange={(e) => switchTenant(e.target.value)}
                className="w-full mt-1 bg-slate-800 border border-slate-700 text-slate-200 py-1.5 px-2 rounded text-xs focus:outline-none focus:ring-1 focus:ring-indigo-500"
              >
                {tenants.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="text-[10px] uppercase font-bold text-slate-500 tracking-wider flex items-center gap-1">
              <Globe className="h-3 w-3 text-slate-400" />
              {t("language")}
            </label>
            <select
              value={locale}
              onChange={(e) => setLocale(e.target.value as Locale)}
              className="w-full mt-1 bg-slate-800 border border-slate-700 text-slate-200 py-1.5 px-2 rounded text-xs focus:outline-none focus:ring-1 focus:ring-indigo-500"
            >
              <option value="en">English (US)</option>
              <option value="ar">العربية (RTL)</option>
              <option value="ur">اردو (RTL)</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="kn">ಕನ್ನಡ (Kannada)</option>
            </select>
          </div>
        </div>
      )}

      {/* Navigation Links */}
      <nav className="flex-1 py-4 space-y-1 overflow-y-auto px-2">
        {filteredNavItems.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(item.href + "/")
          const Icon = item.icon
          const label = t(item.labelKey) || item.labelFallback

          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center space-x-3 space-x-reverse px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                isActive
                  ? "bg-indigo-600 text-white"
                  : "text-slate-400 hover:bg-slate-800 hover:text-slate-100",
                isCollapsed && "justify-center px-2"
              )}
            >
              <Icon className="h-5 w-5 shrink-0" />
              {!isCollapsed && <span>{label}</span>}
            </Link>
          )
        })}
      </nav>

      {/* Bottom Footer Info */}
      <div className="p-4 border-t border-slate-800 flex flex-col space-y-2 text-xs text-slate-500 bg-slate-950/20">
        <div className="flex items-center justify-between">
          {!isCollapsed && <span>{t("status")}</span>}
          {isOnline ? (
            <div className="flex items-center text-emerald-500 gap-1.5">
              <Wifi className="h-3.5 w-3.5" />
              {!isCollapsed && <span>Online</span>}
            </div>
          ) : (
            <div className="flex items-center text-rose-500 gap-1.5">
              <WifiOff className="h-3.5 w-3.5" />
              {!isCollapsed && <span>Offline</span>}
            </div>
          )}
        </div>
        {!isCollapsed && (
          <div className="flex items-center justify-between border-t border-slate-800 pt-2 text-[10px]">
            <span>{branding.shortName || "OS"} Suite</span>
            <span className="font-semibold text-slate-400">2.2.0-prod</span>
          </div>
        )}
      </div>
    </aside>
  )
}
