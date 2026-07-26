import * as React from "react"

export function Footer() {
  return (
    <footer className="py-4 border-t border-slate-200 dark:border-slate-800 text-center text-xs text-slate-500 bg-white dark:bg-slate-900 transition-colors">
      <span>© {new Date().getFullYear()} Education OS Enterprise Platform. All rights reserved.</span>
    </footer>
  )
}
