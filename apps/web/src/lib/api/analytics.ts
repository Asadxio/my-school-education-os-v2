import { ApiResponse } from "./types"
import { enterpriseFetch } from "../api-client"

export interface KPI {
  id: string
  kpi_code: string
  name: string
  category: string
  source_domain: string
  unit?: string
  is_active: boolean
}

export interface IntelligenceSummary {
  kpis_count: number
  active_kpis: number
  predictions_count: number
  automations_count: number
  recommendations_count: number
}

export const analyticsApi = {
  // GET /intelligence/v1/kpis
  getKPIs: async (): Promise<ApiResponse<KPI[]>> => {
    return enterpriseFetch<KPI[]>("/intelligence/v1/kpis")
  },

  // GET /intelligence/v1/summary
  getSummary: async (): Promise<ApiResponse<IntelligenceSummary>> => {
    return enterpriseFetch<IntelligenceSummary>("/intelligence/v1/summary")
  },
}
