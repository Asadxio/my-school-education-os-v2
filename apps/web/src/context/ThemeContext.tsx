import * as React from "react"

export type Theme = "light" | "dark"

export interface ThemeContextType {
  theme: Theme
  toggleTheme: () => void
  highContrast: boolean
  toggleHighContrast: () => void
  reducedMotion: boolean
  toggleReducedMotion: () => void
}

const ThemeContext = React.createContext<ThemeContextType | null>(null)

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = React.useState<Theme>("dark")
  const [highContrast, setHighContrast] = React.useState(false)
  const [reducedMotion, setReducedMotion] = React.useState(false)

  React.useEffect(() => {
    const savedTheme = localStorage.getItem("theme") as Theme | null
    if (savedTheme) {
      setTheme(savedTheme)
      applyTheme(savedTheme)
    } else {
      applyTheme("dark")
    }

    const savedHC = localStorage.getItem("high_contrast") === "true"
    setHighContrast(savedHC)
    applyClass(savedHC, "high-contrast")

    const savedRM = localStorage.getItem("reduced_motion") === "true"
    setReducedMotion(savedRM)
    applyClass(savedRM, "reduced-motion")
  }, [])

  const applyTheme = (t: Theme) => {
    const root = window.document.documentElement
    if (t === "dark") {
      root.classList.add("dark")
    } else {
      root.classList.remove("dark")
    }
  }

  const applyClass = (active: boolean, className: string) => {
    const root = window.document.documentElement
    if (active) {
      root.classList.add(className)
    } else {
      root.classList.remove(className)
    }
  }

  const toggleTheme = () => {
    const nextTheme = theme === "light" ? "dark" : "light"
    setTheme(nextTheme)
    localStorage.setItem("theme", nextTheme)
    applyTheme(nextTheme)
  }

  const toggleHighContrast = () => {
    const nextHC = !highContrast
    setHighContrast(nextHC)
    localStorage.setItem("high_contrast", String(nextHC))
    applyClass(nextHC, "high-contrast")
  }

  const toggleReducedMotion = () => {
    const nextRM = !reducedMotion
    setReducedMotion(nextRM)
    localStorage.setItem("reduced_motion", String(nextRM))
    applyClass(nextRM, "reduced-motion")
  }

  return (
    <ThemeContext.Provider
      value={{
        theme,
        toggleTheme,
        highContrast,
        toggleHighContrast,
        reducedMotion,
        toggleReducedMotion,
      }}
    >
      {children}
    </ThemeContext.Provider>
  )
}

export function useTheme() {
  const context = React.useContext(ThemeContext)
  if (!context) {
    throw new Error("useTheme must be used within a ThemeProvider")
  }
  return context;
}
