import { ApiResponse } from "./types"
import { enterpriseFetch } from "../api-client"

export interface GenerateReportRequest {
  report_type: string
  generated_by: string
  filters?: Record<string, string | number | boolean>
}

export interface GenerateReportResponse {
  id: string
  report_type: string
  generated_by: string
  s3_key: string
}

export const reportsApi = {
  // POST /api/v1/analytics/reports
  generateReport: async (req: GenerateReportRequest): Promise<ApiResponse<GenerateReportResponse>> => {
    return enterpriseFetch<GenerateReportResponse>("/api/v1/analytics/reports", {
      method: "POST",
      body: JSON.stringify(req),
    })
  },
}
