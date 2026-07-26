import { useMutation } from "@tanstack/react-query"
import { reportsApi, GenerateReportRequest } from "../lib/api"

export function useGenerateReport() {
  return useMutation({
    mutationFn: (req: GenerateReportRequest) => reportsApi.generateReport(req),
  })
}
