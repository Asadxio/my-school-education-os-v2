"use client"

import * as React from "react"
import { useRouter, usePathname } from "next/navigation"
import { useAuth } from "../../context/AuthContext"
import { Sidebar } from "./Sidebar"
import { Header } from "./Header"
import { Spinner } from "../ui/Spinner"
import { SkipLink } from "../a11y/SkipLink"
import { PwaPrompt } from "../pwa/PwaPrompt"

export function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const { isAuthenticated, isLoading } = useAuth()
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false)

  React.useEffect(() => {
    // If not loading and not logged in, redirect to login page
    if (!isLoading && !isAuthenticated && pathname !== "/login") {
      router.replace("/login")
    }
  }, [isAuthenticated, isLoading, pathname, router])

  if (isLoading) {
    return (
      <div className="min-h-screen flex flex-col justify-center items-center bg-slate-950">
        <Spinner size="lg" className="mb-4" />
        <span className="text-sm font-semibold text-slate-400">Loading Education OS...</span>
      </div>
    )
  }

  // Login page layout bypasses sidebar/header
  if (pathname === "/login") {
    return <div className="min-h-screen bg-slate-950 flex flex-col">{children}</div>
  }

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 transition-colors duration-200">
      {/* Keyboard Accessibility Skip Link */}
      <SkipLink />

      {/* Sidebar for desktop view */}
      <div className="hidden md:flex shrink-0">
        <Sidebar />
      </div>

      {/* Mobile Drawer Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-950/50 backdrop-blur-xs"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative flex w-64 flex-1 flex-col bg-slate-900 animate-slide-in">
            <Sidebar />
          </div>
        </div>
      )}

      {/* Main Workspace Frame */}
      <div className="flex flex-col flex-1 min-w-0" id="main-content">
        <Header onMobileMenuToggle={() => setMobileMenuOpen(true)} />
        <main className="flex-1 overflow-y-auto bg-slate-50 dark:bg-slate-950 p-4 md:p-6">
          <React.Suspense
            fallback={
              <div className="flex h-full w-full justify-center items-center">
                <Spinner />
              </div>
            }
          >
            {children}
          </React.Suspense>
        </main>
      </div>

      {/* PWA Prompt Overlays */}
      <PwaPrompt />
    </div>
  )
}
