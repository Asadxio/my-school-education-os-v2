import * as React from "react"
import { render, screen, act } from "@testing-library/react"
import { AuthProvider, useAuth } from "../context/AuthContext"
import { WhiteLabelProvider, useWhiteLabel } from "../context/WhiteLabelContext"
import { FeatureFlagsProvider, useFeatureFlags } from "../context/FeatureFlagContext"
import { I18nProvider, useI18n } from "../context/I18nContext"
import { OfflineProvider, useOffline } from "../context/OfflineContext"
import { ThemeProvider, useTheme } from "../context/ThemeContext"
import { secureStorage } from "../lib/secureStorage"

// Mock next/navigation
const mockPush = jest.fn()
const mockReplace = jest.fn()
jest.mock("next/navigation", () => ({
  useRouter() {
    return {
      push: mockPush,
      replace: mockReplace,
    }
  },
  usePathname() {
    return "/dashboard"
  },
}))

// Mock queryClient
const mockQueryClear = jest.fn()
jest.mock("@tanstack/react-query", () => ({
  useQueryClient() {
    return {
      clear: mockQueryClear,
    }
  },
  QueryClientProvider({ children }: { children: React.ReactNode }) {
    return <>{children}</>
  },
  QueryClient: jest.fn().mockImplementation(() => ({
    clear: mockQueryClear,
  })),
}))

// Component to inspect Auth state in tests
function AuthInspector() {
  const { activeTenantId, switchTenant } = useAuth()
  return (
    <div>
      <span data-testid="active-tenant">{activeTenantId}</span>
      <button onClick={() => switchTenant("tenant-new-id")} data-testid="switch-btn">Switch</button>
    </div>
  )
}

// Component to inspect WhiteLabel state in tests
function WhiteLabelInspector() {
  const { branding, updateBranding } = useWhiteLabel()
  return (
    <div>
      <span data-testid="app-name">{branding.appName}</span>
      <span data-testid="primary-color">{branding.primaryColor}</span>
      <button onClick={() => updateBranding({ appName: "New Brand Title" })} data-testid="update-brand">
        Update
      </button>
    </div>
  )
}

// Component to inspect FeatureFlags
function FlagsInspector() {
  const { flags, toggleFlag } = useFeatureFlags()
  return (
    <div>
      <span data-testid="flag-admissions">{flags.admissions ? "YES" : "NO"}</span>
      <button onClick={() => toggleFlag("admissions")} data-testid="toggle-flag">Toggle</button>
    </div>
  )
}

// Component to inspect I18n
function I18nInspector() {
  const { locale, setLocale, t, isRtl } = useI18n()
  return (
    <div>
      <span data-testid="locale-lang">{locale}</span>
      <span data-testid="locale-dir">{isRtl ? "RTL" : "LTR"}</span>
      <span data-testid="translation">{t("dashboard")}</span>
      <button onClick={() => setLocale("ar")} data-testid="set-ar-btn">Set Arabic</button>
    </div>
  )
}

// Component to inspect OfflineSync
function OfflineInspector() {
  const { isOnline, queue, queueMutation } = useOffline()
  return (
    <div>
      <span data-testid="online-status">{isOnline ? "ONLINE" : "OFFLINE"}</span>
      <span data-testid="queue-count">{queue.length}</span>
      <button
        onClick={() => queueMutation("/api/v1/admissions", "POST", {}, "Add Student offline")}
        data-testid="queue-btn"
      >
        Queue Action
      </button>
    </div>
  )
}

describe("Enterprise SaaS Core Features Suite", () => {
  beforeEach(() => {
    localStorage.clear()
    jest.clearAllMocks()
  })

  test("Multi-Tenant Isolation & Cache Clear Triggering", () => {
    render(
      <AuthProvider>
        <AuthInspector />
      </AuthProvider>
    )

    // Verify initial active tenant ID matches default seed
    expect(screen.getByTestId("active-tenant").textContent).toBe("01901300-0000-7000-8000-000000000001")

    // Switch tenant
    const btn = screen.getByTestId("switch-btn")
    act(() => {
      btn.click()
    })

    // Tenant switches and query cache clears immediately to block leak
    expect(screen.getByTestId("active-tenant").textContent).toBe("tenant-new-id")
    expect(mockQueryClear).toHaveBeenCalledTimes(1)
  })

  test("White-label CSS variable dynamic injection settings", () => {
    render(
      <AuthProvider>
        <WhiteLabelProvider>
          <WhiteLabelInspector />
        </WhiteLabelProvider>
      </AuthProvider>
    )

    const titleEl = screen.getByTestId("app-name")
    expect(titleEl.textContent).toBe("Greenwood Global Academics")

    // Update branding
    const updateBtn = screen.getByTestId("update-brand")
    act(() => {
      updateBtn.click()
    })

    expect(titleEl.textContent).toBe("New Brand Title")
  })

  test("Feature Flags conditional toggles", () => {
    render(
      <AuthProvider>
        <FeatureFlagsProvider>
          <FlagsInspector />
        </FeatureFlagsProvider>
      </AuthProvider>
    )

    const flagEl = screen.getByTestId("flag-admissions")
    expect(flagEl.textContent).toBe("YES")

    const toggleBtn = screen.getByTestId("toggle-flag")
    act(() => {
      toggleBtn.click()
    })

    expect(flagEl.textContent).toBe("NO")
  })

  test("I18n locale switcher, RTL toggles & translations lookup", () => {
    render(
      <I18nProvider>
        <I18nInspector />
      </I18nProvider>
    )

    expect(screen.getByTestId("locale-lang").textContent).toBe("en")
    expect(screen.getByTestId("locale-dir").textContent).toBe("LTR")
    expect(screen.getByTestId("translation").textContent).toBe("Dashboard")

    // Switch language to Arabic (RTL)
    const setArBtn = screen.getByTestId("set-ar-btn")
    act(() => {
      setArBtn.click()
    })

    expect(screen.getByTestId("locale-lang").textContent).toBe("ar")
    expect(screen.getByTestId("locale-dir").textContent).toBe("RTL")
    expect(screen.getByTestId("translation").textContent).toBe("لوحة القيادة")
  })

  test("Offline Sync Queue preservation", () => {
    render(
      <AuthProvider>
        <OfflineProvider>
          <OfflineInspector />
        </OfflineProvider>
      </AuthProvider>
    )

    expect(screen.getByTestId("online-status").textContent).toBe("ONLINE")
    expect(screen.getByTestId("queue-count").textContent).toBe("0")

    const queueBtn = screen.getByTestId("queue-btn")
    act(() => {
      queueBtn.click()
    })

    expect(screen.getByTestId("queue-count").textContent).toBe("1")
  })

  test("Secure Storage cryptography obfuscation matches spec", () => {
    // Save plain-text configuration data
    secureStorage.setItem("user_theme_preference", { theme: "contrast" })
    
    // Key is hashed and value is encrypted (does not contain plaintext "contrast")
    const rawVal = localStorage.getItem("h_2g999p") || ""
    expect(rawVal).not.toContain("contrast")

    // Retrieving parses back successfully
    const parsed = secureStorage.getJSON<{ theme: string }>("user_theme_preference")
    expect(parsed?.theme).toBe("contrast")
  })

  test("Secure Storage filters out sensitive keys to prevent leakage", () => {
    const warnSpy = jest.spyOn(console, "warn").mockImplementation(() => {})
    
    secureStorage.setItem("jwt_session_token", "secret-key-12345")
    
    // Should block writing sensitive items to disk
    expect(localStorage.length).toBe(0)
    expect(warnSpy).toHaveBeenCalled()
    
    warnSpy.mockRestore()
  })
})
