"use client"

import * as React from "react"
import { useRouter } from "next/navigation"
import { Search, Sparkles, X, ChevronRight, CornerDownLeft, BookOpen, GraduationCap, Users, FolderCheck, Settings } from "lucide-react"

interface SearchItem {
  id: string
  title: string
  category: "Students" | "Teachers" | "Admissions" | "Library" | "LMS" | "Reports" | "Settings"
  href: string
}

const SEARCH_CATALOGUE: SearchItem[] = [
  { id: "s1", title: "Sarah Connor (Head of Science)", category: "Teachers", href: "/app/hr" },
  { id: "s2", title: "Marcus Wright (IT Admin)", category: "Teachers", href: "/app/hr" },
  { id: "s3", title: "Kyle Reese (Grade 12)", category: "Students", href: "/app/student" },
  { id: "s4", title: "John Connor (Grade 10)", category: "Students", href: "/app/student" },
  { id: "s5", title: "Physics Lab Microscope X-400", category: "Library", href: "/app/library" },
  { id: "s6", title: "Enterprise Fee Ledger", category: "Reports", href: "/app/reports" },
  { id: "s7", title: "Branding and Custom Themes Settings", category: "Settings", href: "/app/settings" },
  { id: "s8", title: "Syllabus Plan & Assignment Uploads", category: "LMS", href: "/app/lms" },
  { id: "s9", title: "Admissions Verification Funnel", category: "Admissions", href: "/app/admissions" },
]

interface GlobalSearchProps {
  isOpen: boolean
  onClose: () => void
}

export function GlobalSearch({ isOpen, onClose }: GlobalSearchProps) {
  const router = useRouter()
  const [query, setQuery] = React.useState("")
  const [selectedIndex, setSelectedIndex] = React.useState(0)
  const [recentSearches, setRecentSearches] = React.useState<SearchItem[]>([])

  // Load recent searches from localStorage on mount
  React.useEffect(() => {
    if (typeof window !== "undefined") {
      const saved = localStorage.getItem("recent_searches")
      if (saved) {
        try { setRecentSearches(JSON.parse(saved)); } catch (e) { console.error(e); }
      }
    }
  }, [])

  // Handle keyboard hotkeys
  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!isOpen) return

      if (e.key === "Escape") {
        e.preventDefault()
        onClose()
      } else if (e.key === "ArrowDown") {
        e.preventDefault()
        setSelectedIndex((prev) => (prev + 1) % filteredResults.length)
      } else if (e.key === "ArrowUp") {
        e.preventDefault()
        setSelectedIndex((prev) => (prev - 1 + filteredResults.length) % filteredResults.length)
      } else if (e.key === "Enter") {
        e.preventDefault()
        if (filteredResults[selectedIndex]) {
          handleSelect(filteredResults[selectedIndex])
        }
      }
    }
    window.addEventListener("keydown", handleKeyDown)
    return () => window.removeEventListener("keydown", handleKeyDown)
  }, [isOpen, query, selectedIndex])

  const filteredResults = query.trim() === ""
    ? SEARCH_CATALOGUE.slice(0, 4) // Show standard pins when empty
    : SEARCH_CATALOGUE.filter((item) =>
        item.title.toLowerCase().includes(query.toLowerCase()) ||
        item.category.toLowerCase().includes(query.toLowerCase())
      )

  const handleSelect = (item: SearchItem) => {
    // Add to recents
    const updated = [item, ...recentSearches.filter((r) => r.id !== item.id)].slice(0, 3)
    setRecentSearches(updated)
    localStorage.setItem("recent_searches", JSON.stringify(updated))

    router.push(item.href)
    onClose()
    setQuery("")
  }

  if (!isOpen) return null

  const getCategoryIcon = (category: string) => {
    switch (category) {
      case "Teachers": return <Users className="h-4 w-4 text-emerald-500" />
      case "Students": return <Users className="h-4 w-4 text-indigo-500" />
      case "Library": return <BookOpen className="h-4 w-4 text-amber-500" />
      case "LMS": return <GraduationCap className="h-4 w-4 text-cyan-500" />
      case "Reports": return <FolderCheck className="h-4 w-4 text-indigo-500" />
      case "Settings": return <Settings className="h-4 w-4 text-slate-500" />
      default: return <Sparkles className="h-4 w-4 text-indigo-500" />
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh] px-4">
      {/* Backdrop */}
      <div className="fixed inset-0 bg-slate-950/40 backdrop-blur-sm" onClick={onClose} />

      {/* Dialog container */}
      <div className="relative w-full max-w-xl overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl transition-all animate-in fade-in zoom-in-95 duration-150">
        {/* Search Input bar */}
        <div className="flex items-center border-b border-slate-100 dark:border-slate-800 px-4">
          <Search className="h-5 w-5 text-slate-400 dark:text-slate-500 mr-3" />
          <input
            className="flex-1 bg-transparent py-4 text-sm text-slate-900 dark:text-slate-100 placeholder-slate-400 focus:outline-none"
            placeholder="Type to search students, teachers, courses, reports..."
            value={query}
            onChange={(e) => {
              setQuery(e.target.value)
              setSelectedIndex(0)
            }}
            autoFocus
          />
          <button onClick={onClose} className="p-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 transition-colors">
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Results layout */}
        <div className="max-h-[320px] overflow-y-auto p-2 space-y-2">
          {filteredResults.length === 0 ? (
            <div className="py-6 text-center text-xs text-slate-400">
              No results found for &quot;{query}&quot;
            </div>
          ) : (
            <>
              {query.trim() === "" && (
                <div className="px-3 pt-2 pb-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  Pinned Shortcuts & Recommendations
                </div>
              )}
              {filteredResults.map((item, index) => (
                <button
                  key={item.id}
                  onClick={() => handleSelect(item)}
                  onMouseEnter={() => setSelectedIndex(index)}
                  className={`w-full flex items-center justify-between p-2.5 rounded-lg text-left text-xs transition-colors ${
                    index === selectedIndex
                      ? "bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100"
                      : "text-slate-700 dark:text-slate-300"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    {getCategoryIcon(item.category)}
                    <div>
                      <div className="font-semibold">{item.title}</div>
                      <div className="text-[10px] text-slate-400 mt-0.5 capitalize">{item.category}</div>
                    </div>
                  </div>
                  {index === selectedIndex && (
                    <div className="flex items-center gap-1 text-[10px] text-slate-400">
                      <span>Select</span>
                      <CornerDownLeft className="h-3 w-3" />
                    </div>
                  )}
                </button>
              ))}
            </>
          )}

          {/* Recent Searches */}
          {recentSearches.length > 0 && query.trim() === "" && (
            <div className="border-t border-slate-100 dark:border-slate-800 pt-2 mt-2">
              <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                Recent Searches
              </div>
              {recentSearches.map((item) => (
                <button
                  key={`rec-${item.id}`}
                  onClick={() => handleSelect(item)}
                  className="w-full flex items-center gap-3 p-2 rounded-lg text-left text-xs text-slate-500 hover:bg-slate-50 dark:hover:bg-slate-800/40"
                >
                  {getCategoryIcon(item.category)}
                  <span>{item.title}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Footer shortcuts helper */}
        <div className="flex items-center justify-between border-t border-slate-100 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 px-4 py-2 text-[10px] text-slate-400 font-medium">
          <div className="flex gap-3">
            <span><kbd className="bg-white dark:bg-slate-800 border px-1 rounded shadow-sm">↑↓</kbd> Navigate</span>
            <span><kbd className="bg-white dark:bg-slate-800 border px-1 rounded shadow-sm">Enter</kbd> Open</span>
            <span><kbd className="bg-white dark:bg-slate-800 border px-1 rounded shadow-sm">ESC</kbd> Close</span>
          </div>
          <div>Global Search</div>
        </div>
      </div>
    </div>
  )
}
