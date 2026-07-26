import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { settingsApi, OrgSettings } from "../lib/api"

export const settingsKeys = {
  all: ["settings"] as const,
  org: () => [...settingsKeys.all, "org"] as const,
}

export function useOrgSettings() {
  return useQuery({
    queryKey: settingsKeys.org(),
    queryFn: async () => {
      const res = await settingsApi.getOrgSettings()
      if (!res.success || !res.data) {
        // Fallback mock settings (Requires Live Backend API)
        const mockSettings: OrgSettings = {
          org_name: "Greenwood International Academy",
          contact_email: "admin@greenwood.edu",
          contact_phone: "+1 555-0199",
          academic_year: "2026-2027",
          primary_color: "#4f46e5",
          timezone: "UTC-5 (EST)",
          currency: "USD ($)",
        }
        return mockSettings
      }
      return res.data
    },
  })
}

export function useUpdateOrgSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (settings: OrgSettings) => settingsApi.updateOrgSettings(settings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: settingsKeys.org() })
    },
  })
}
