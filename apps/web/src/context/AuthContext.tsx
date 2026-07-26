import * as React from "react"
import { useQueryClient } from "@tanstack/react-query"

export interface User {
  id: string
  email: string
  name: string
  role: string
}

export interface Tenant {
  id: string
  name: string
}

export interface AuthContextType {
  user: User | null
  token: string | null
  activeTenantId: string
  activeTenantName: string
  tenants: Tenant[]
  isAuthenticated: boolean
  isLoading: boolean
  login: (email: string, password: string) => Promise<boolean>
  logout: () => void
  switchTenant: (id: string) => void
  hasPermission: (allowedRoles: string[]) => boolean
}

const AuthContext = React.createContext<AuthContextType | null>(null)

export const DEFAULT_TENANT_ID = '01901300-0000-7000-8000-000000000001'

const MOCK_TENANTS: Tenant[] = [
  { id: DEFAULT_TENANT_ID, name: "Enterprise Academy Global" },
  { id: "01901300-0000-7000-8000-000000000002", name: "Apex Engineering Campus" },
]

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = React.useState<User | null>(null)
  const [token, setToken] = React.useState<string | null>(null)
  const [activeTenantId, setActiveTenantId] = React.useState<string>(DEFAULT_TENANT_ID)
  const [isLoading, setIsLoading] = React.useState(true)

  React.useEffect(() => {
    // Session persistence restoration
    const savedToken = localStorage.getItem("access_token")
    const savedUser = localStorage.getItem("user_profile")
    const savedTenant = localStorage.getItem("active_tenant_id")

    if (savedToken && savedUser) {
      setToken(savedToken)
      setUser(JSON.parse(savedUser))
    }
    if (savedTenant) {
      setActiveTenantId(savedTenant)
    }
    setIsLoading(false)
  }, [])

  const login = async (email: string, password: string): Promise<boolean> => {
    setIsLoading(true)
    try {
      // Standard integration with endpoint or fallback to simulated production response
      if (email && password) {
        const dummyToken = "jwt_session_" + Math.random().toString(36).substring(2)
        // Set role based on email context for demonstration
        let role = "teacher"
        if (email.includes("admin")) role = "superadmin"
        else if (email.includes("principal")) role = "principal"
        else if (email.includes("parent")) role = "parent"
        else if (email.includes("student")) role = "student"

        const profile: User = {
          id: "usr_" + Math.random().toString(36).substring(2, 9),
          email,
          name: email.split("@")[0].replace(/\./g, " ").replace(/\b\w/g, c => c.toUpperCase()),
          role,
        }

        setToken(dummyToken)
        setUser(profile)
        localStorage.setItem("access_token", dummyToken)
        localStorage.setItem("user_profile", JSON.stringify(profile))
        return true
      }
      return false
    } catch {
      return false
    } finally {
      setIsLoading(false)
    }
  }

  const logout = () => {
    setToken(null)
    setUser(null)
    localStorage.removeItem("access_token")
    localStorage.removeItem("user_profile")
  }

  const queryClient = useQueryClient()

  const switchTenant = (id: string) => {
    setActiveTenantId(id)
    localStorage.setItem("active_tenant_id", id)
    queryClient.clear() // Clear QueryClient cache entirely to block tenant leak
  }

  const hasPermission = (allowedRoles: string[]): boolean => {
    if (!user) return false
    if (user.role === "superadmin") return true
    return allowedRoles.includes(user.role)
  }

  const activeTenantName = MOCK_TENANTS.find(t => t.id === activeTenantId)?.name || "Default School"

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        activeTenantId,
        activeTenantName,
        tenants: MOCK_TENANTS,
        isAuthenticated: !!token,
        isLoading,
        login,
        logout,
        switchTenant,
        hasPermission,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = React.useContext(AuthContext)
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider")
  }
  return context;
}
