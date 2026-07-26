import os
import json

base_path = "C:/Users/xioas/antigravity/silly-volta/apps/web/src/app/app"

roles = [
    "superadmin",
    "schoolowner",
    "principal",
    "teacher",
    "student",
    "parent",
    "hr",
    "finance",
    "library",
    "inventory",
    "admissions"
]

layout_template = """export default function {Role}Layout({{ children }}: {{ children: React.ReactNode }}) {{
  return (
    <div className="flex flex-col min-h-screen">
      <header className="flex h-14 lg:h-[60px] items-center gap-4 border-b bg-gray-100/40 px-6 dark:bg-gray-800/40">
        <div className="flex-1">
          <h1 className="font-semibold text-lg">{Role} Dashboard</h1>
        </div>
      </header>
      <main className="flex-1 p-4 md:p-6">
        {{children}}
      </main>
    </div>
  )
}}
"""

page_template = """'use client'
import {{ useQuery }} from '@tanstack/react-query'
import {{ useState }} from 'react'

export default function {Role}Page() {{
  const [page, setPage] = useState(1)
  const {{ data, isLoading, isError, error }} = useQuery({{
    queryKey: ['{role}Data', page],
    queryFn: async () => {{
      const res = await fetch(`/api/{role}/data?page=${{page}}`)
      if (!res.ok) throw new Error('Network response was not ok')
      return res.json()
    }},
    retry: false
  }})

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold tracking-tight">Overview</h2>
      <div className="flex items-center space-x-2">
        <input 
          type="text" 
          placeholder="Search..." 
          className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 max-w-sm"
        />
      </div>
      <div className="rounded-md border">
        {{isLoading ? (
          <div className="p-8 text-center text-muted-foreground">Loading...</div>
        ) : isError ? (
          <div className="p-8 text-center text-red-500">Error: {{(error as Error).message}}</div>
        ) : data?.items?.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">No data found.</div>
        ) : (
          <div className="p-8 text-center">
            <p>Data loaded successfully.</p>
          </div>
        )}}
      </div>
      <div className="flex items-center justify-end space-x-2 py-4">
        <button 
          onClick={{() => setPage(p => Math.max(1, p - 1))}}
          disabled={{page === 1}}
          className="inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 border border-input bg-background hover:bg-accent hover:text-accent-foreground h-10 px-4 py-2"
        >
          Previous
        </button>
        <button 
          onClick={{() => setPage(p => p + 1)}}
          className="inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 border border-input bg-background hover:bg-accent hover:text-accent-foreground h-10 px-4 py-2"
        >
          Next
        </button>
      </div>
    </div>
  )
}}
"""

loading_template = """export default function Loading() {{
  return (
    <div className="flex h-[50vh] w-full items-center justify-center">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gray-900"></div>
    </div>
  )
}}
"""

error_template = """'use client'
export default function Error({{
  error,
  reset,
}}: {{
  error: Error & {{ digest?: string }}
  reset: () => void
}}) {{
  return (
    <div className="flex h-[50vh] w-full flex-col items-center justify-center space-y-4">
      <h2 className="text-xl font-semibold">Something went wrong!</h2>
      <p className="text-sm text-gray-500">{{error.message}}</p>
      <button
        onClick={{() => reset()}}
        className="inline-flex items-center justify-center rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-gray-50 shadow hover:bg-gray-900/90"
      >
        Try again
      </button>
    </div>
  )
}}
"""

for role in roles:
    role_dir = os.path.join(base_path, role)
    os.makedirs(role_dir, exist_ok=True)
    
    role_title = role.capitalize()
    if role == "superadmin": role_title = "Super Admin"
    if role == "schoolowner": role_title = "School Owner"
    
    with open(os.path.join(role_dir, "layout.tsx"), "w") as f:
        f.write(layout_template.format(Role=role_title))
        
    with open(os.path.join(role_dir, "page.tsx"), "w") as f:
        f.write(page_template.format(Role=role_title.replace(" ", ""), role=role))
        
    with open(os.path.join(role_dir, "loading.tsx"), "w") as f:
        f.write(loading_template)
        
    with open(os.path.join(role_dir, "error.tsx"), "w") as f:
        f.write(error_template)

print("Dashboards created successfully!")
