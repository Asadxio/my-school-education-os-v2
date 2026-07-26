"use client"

import * as React from "react"
import { AuthProvider } from "../context/AuthContext"
import { ThemeProvider } from "../context/ThemeContext"
import { WhiteLabelProvider } from "../context/WhiteLabelContext"
import { FeatureFlagsProvider } from "../context/FeatureFlagContext"
import { I18nProvider } from "../context/I18nContext"
import { OfflineProvider } from "../context/OfflineContext"
import { AppShell } from "../components/layout/AppShell"
import { Providers } from "../components/providers"
import "./globals.css"

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-slate-50 text-slate-950 dark:bg-slate-950 dark:text-slate-50 transition-colors duration-200">
        <Providers>
          <AuthProvider>
            <WhiteLabelProvider>
              <FeatureFlagsProvider>
                <I18nProvider>
                  <OfflineProvider>
                    <ThemeProvider>
                      <AppShell>{children}</AppShell>
                    </ThemeProvider>
                  </OfflineProvider>
                </I18nProvider>
              </FeatureFlagsProvider>
            </WhiteLabelProvider>
          </AuthProvider>
        </Providers>
      </body>
    </html>
  )
}

