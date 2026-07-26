"use client"

import * as React from "react"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"

/**
 * Global QueryClient configuration for the Education OS frontend.
 *
 * Strategy:
 * - staleTime: 30s — data is fresh for 30 seconds after fetch
 * - gcTime: 5 minutes — unused cache cleared after 5 minutes
 * - retry: 2 — auto-retry on network failure, but not on 4xx errors
 * - refetchOnWindowFocus: true — re-validates on tab switch
 */
function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30 * 1000, // 30 seconds
        gcTime: 5 * 60 * 1000, // 5 minutes
        retry: (failureCount, error) => {
          // Do not retry on client errors (4xx)
          if (error instanceof Error && error.message.includes("HTTP_4")) return false
          return failureCount < 2
        },
        refetchOnWindowFocus: true,
        refetchOnReconnect: true,
      },
      mutations: {
        retry: 0,
      },
    },
  })
}

let browserQueryClient: QueryClient | undefined = undefined

function getQueryClient() {
  if (typeof window === "undefined") {
    // Server: always make a new query client
    return makeQueryClient()
  }
  // Browser: make a new query client if we don't already have one
  if (!browserQueryClient) browserQueryClient = makeQueryClient()
  return browserQueryClient
}

export function Providers({ children }: { children: React.ReactNode }) {
  const queryClient = getQueryClient()

  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  )
}
