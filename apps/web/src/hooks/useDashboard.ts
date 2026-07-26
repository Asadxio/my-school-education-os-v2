/**
 * TanStack Query hook for Dashboard KPIs.
 */
import { useQuery } from "@tanstack/react-query"
import { dashboardApi } from "../lib/api"

export const dashboardKeys = {
  kpis: () => ["dashboard", "kpis"] as const,
}

export function useDashboardKPIs() {
  return useQuery({
    queryKey: dashboardKeys.kpis(),
    queryFn: () => dashboardApi.getKPIs(),
    staleTime: 60 * 1000,
    refetchInterval: 5 * 60 * 1000,
  })
}

export function useRoleDashboard() {
  return useQuery({
    queryKey: ["dashboard", "role"] as const,
    queryFn: async () => {
      const res = await dashboardApi.getRoleDashboard()
      if (!res.success) {
        throw new Error(res.error?.message || "Failed to load role dashboard")
      }
      return res.data
    },
    staleTime: 30 * 1000,
  })
}
