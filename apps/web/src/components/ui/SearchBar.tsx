import * as React from "react"
import { cn } from "../../lib/utils"
import { Search } from "lucide-react"

export interface SearchBarProps extends React.InputHTMLAttributes<HTMLInputElement> {
  onSearch?: (value: string) => void
}

export function SearchBar({ className, onSearch, onChange, ...props }: SearchBarProps) {
  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (onChange) onChange(e)
    if (onSearch) onSearch(e.target.value)
  }

  return (
    <div className={cn("relative w-full max-w-xs", className)}>
      <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400 dark:text-slate-500" />
      <input
        type="search"
        placeholder="Search..."
        onChange={handleChange}
        className="w-full rounded-md border border-slate-300 bg-white py-2 pl-9 pr-4 text-sm shadow-sm transition-colors focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
        {...props}
      />
    </div>
  )
}
