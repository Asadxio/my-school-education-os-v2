"use client"

import * as React from "react"
import { usePathname, useRouter } from "next/navigation"
import { useAuth } from "../../context/AuthContext"
import { useTheme } from "../../context/ThemeContext"
import { useI18n } from "../../context/I18nContext"
import { useOffline } from "../../context/OfflineContext"
import { useWhiteLabel } from "../../context/WhiteLabelContext"
import { getBreadcrumbs } from "../../lib/navigation"
import { Bell, Sun, Moon, LogOut, User, Menu, Search, WifiOff } from "lucide-react"
import { Avatar } from "../ui/Avatar"
import { GlobalSearch } from "../ui/GlobalSearch"

export interface HeaderProps {
  onMobileMenuToggle?: () => void
}

export function Header({ onMobileMenuToggle }: HeaderProps) {
  const pathname = usePathname()
  const router = useRouter()
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const { t, isRtl } = useI18n()
  const { isOnline } = useOffline()
  const { branding } = useWhiteLabel()
  const [showProfileMenu, setShowProfileMenu] = React.useState(false)
  const [showSearch, setShowSearch] = React.useState(false)

  const breadcrumbs = getBreadcrumbs(pathname)

  const handleLogout = () => {
    logout()
    router.push("/login")
  }

  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault()
        setShowSearch((prev) => !prev)
      }
    }
    window.addEventListener("keydown", handleKeyDown)
    return () => window.removeEventListener("keydown", handleKeyDown)
  }, [])

  return (
    <header
      className="h-16 border-b border-slate-200 bg-white px-4 md:px-6 flex items-center justify-between dark:border-slate-800 dark:bg-slate-900 transition-colors"
      dir={isRtl ? "rtl" : "ltr"}
    >
      {/* Left section: Mobile menu and Breadcrumbs */}
      <div className="flex items-center space-x-4 space-x-reverse">
        {onMobileMenuToggle && (
          <button
            onClick={onMobileMenuToggle}
            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 md:hidden transition-colors dark:text-slate-100"
            aria-label="Menu"
          >
            <Menu className="h-5 w-5" />
          </button>
        )}

        <nav aria-label="Breadcrumb" className="hidden sm:block">
          <ol className="flex items-center space-x-2 text-xs font-semibold text-slate-500 dark:text-slate-400 space-x-reverse">
            {breadcrumbs.map((crumb, idx) => (
              <React.Fragment key={crumb.href}>
                {idx > 0 && <span className="text-slate-400">/</span>}
                <li>
                  {crumb.current ? (
                    <span className="text-slate-900 dark:text-slate-200 font-bold">
                      {t(crumb.label.toLowerCase() as any) || crumb.label}
                    </span>
                  ) : (
                    <span className="hover:text-slate-700 dark:hover:text-slate-300">
                      {t(crumb.label.toLowerCase() as any) || crumb.label}
                    </span>
                  )}
                </li>
              </React.Fragment>
            ))}
          </ol>
        </nav>
      </div>

      {/* Right section: System controls, Notifications, Theme, Profile */}
      <div className="flex items-center space-x-4 space-x-reverse">
        {/* Offline Indicator Alert Banner */}
        {!isOnline && (
          <div className="flex items-center gap-1 bg-red-950/40 text-red-500 border border-red-900/50 px-2 py-1 rounded text-xs animate-pulse">
            <WifiOff className="h-3.5 w-3.5" />
            <span className="hidden lg:inline">Offline Mode</span>
          </div>
        )}

        {/* Universal Search Command palette button */}
        <button
          onClick={() => setShowSearch(true)}
          className="flex items-center space-x-2 space-x-reverse px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-800 text-xs text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
          aria-label="Universal Search"
        >
          <Search className="h-3.5 w-3.5" />
          <span className="hidden md:inline">{t("search")}</span>
          <kbd className="bg-slate-100 dark:bg-slate-800 px-1 rounded shadow-sm text-[9px] font-mono">Ctrl+K</kbd>
        </button>

        <span className="text-xs text-slate-400 hidden lg:inline-block font-medium">
          {branding.appName}
        </span>

        {/* Theme Toggle */}
        <button
          onClick={toggleTheme}
          className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors dark:text-slate-100"
          aria-label="Toggle theme"
        >
          {theme === "light" ? <Moon className="h-5 w-5" /> : <Sun className="h-5 w-5" />}
        </button>

        {/* Notifications */}
        <div className="relative">
          <button
            onClick={() => router.push("/app/notifications")}
            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors relative dark:text-slate-100"
            aria-label="Notifications"
          >
            <Bell className="h-5 w-5" />
            <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-red-500" />
          </button>
        </div>

        {/* User profile avatar and menu */}
        <div className="relative">
          <button
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className="flex items-center space-x-2 space-x-reverse focus:outline-none"
            aria-label="User Profile"
          >
            <Avatar fallback={user?.name ? user.name.substring(0, 2).toUpperCase() : "U"} />
          </button>

          {showProfileMenu && (
            <div className="absolute right-0 mt-2 w-56 rounded-md border border-slate-200 bg-white p-2 shadow-lg dark:border-slate-800 dark:bg-slate-900 z-50 animate-fade-in text-sm">
              <div className="px-3 py-2 border-b border-slate-100 dark:border-slate-800 mb-1">
                <p className="font-semibold text-slate-800 dark:text-slate-200">{user?.name}</p>
                <p className="text-xs text-slate-400 capitalize mt-0.5">{user?.role}</p>
              </div>

              <button className="w-full flex items-center space-x-2 space-x-reverse px-3 py-2 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-md transition-colors text-left">
                <User className="h-4 w-4" />
                <span>My Profile</span>
              </button>

              <button
                onClick={handleLogout}
                className="w-full flex items-center space-x-2 space-x-reverse px-3 py-2 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/20 rounded-md transition-colors text-left"
              >
                <LogOut className="h-4 w-4" />
                <span>{t("cancel") === "Cancel" ? "Log Out" : "تسجيل الخروج"}</span>
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Search Overlay */}
      <GlobalSearch isOpen={showSearch} onClose={() => setShowSearch(false)} />
    </header>
  )
}
