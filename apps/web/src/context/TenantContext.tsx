import { useAuth } from "./AuthContext"

export function useTenant() {
  const { activeTenantId, switchTenant, activeTenantName, tenants } = useAuth()
  return {
    tenantId: activeTenantId,
    switchTenant,
    schoolName: activeTenantName,
    tenants,
  }
}
