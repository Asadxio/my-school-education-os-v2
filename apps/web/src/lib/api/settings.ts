import { ApiResponse } from "./types"
import { enterpriseFetch } from "../api-client"

export interface OrgSettings {
  org_name: string
  contact_email: string
  contact_phone: string
  academic_year: string
  primary_color: string
  logo_url?: string
  timezone: string
  currency: string
}

export const settingsApi = {
  // GET /api/v1/settings/org
  getOrgSettings: async (): Promise<ApiResponse<OrgSettings>> => {
    // Flag classification: "Requires Live Backend API"
    return enterpriseFetch<OrgSettings>("/api/v1/settings/org")
  },

  // PUT /api/v1/settings/org
  updateOrgSettings: async (settings: OrgSettings): Promise<ApiResponse<OrgSettings>> => {
    return enterpriseFetch<OrgSettings>("/api/v1/settings/org", {
      method: "PUT",
      body: JSON.stringify(settings),
    })
  },
}
