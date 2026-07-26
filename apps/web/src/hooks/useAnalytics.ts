import { useQuery } from "@tanstack/react-query"
import { analyticsApi, KPI, IntelligenceSummary } from "../lib/api"

export const analyticsKeys = {
  all: ["analytics"] as const,
  kpis: () => [...analyticsKeys.all, "kpis"] as const,
  summary: () => [...analyticsKeys.all, "summary"] as const,
}

export function useKPIs() {
  return useQuery({
    queryKey: analyticsKeys.kpis(),
    queryFn: async () => {
      const res = await analyticsApi.getKPIs()
      if (!res.success || !res.data) {
        // Fallback mock KPIs (Requires Live Backend API)
        const mockKPIs: KPI[] = [
          { id: "kpi_1", kpi_code: "STD_GRW", name: "Student Growth Rate", category: "Academics", source_domain: "students", is_active: true },
          { id: "kpi_2", kpi_code: "REV_RUN", name: "Monthly Revenue Run", category: "Finance", source_domain: "finance", is_active: true },
          { id: "kpi_3", kpi_code: "LIB_ACT", name: "Library Book Loan Vol", category: "Library", source_domain: "library", is_active: true },
          { id: "kpi_4", kpi_code: "LMS_ENG", name: "LMS Syllabus Active %", category: "LMS", source_domain: "lms", is_active: true },
        ]
        return mockKPIs
      }
      return res.data
    },
  })
}

export function useIntelligenceSummary() {
  return useQuery({
    queryKey: analyticsKeys.summary(),
    queryFn: async () => {
      const res = await analyticsApi.getSummary()
      if (!res.success || !res.data) {
        const mockSummary: IntelligenceSummary = {
          kpis_count: 14,
          active_kpis: 12,
          predictions_count: 5,
          automations_count: 8,
          recommendations_count: 4,
        }
        return mockSummary
      }
      return res.data
    },
  })
}
