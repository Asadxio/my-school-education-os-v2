import * as React from "react"
import { cn } from "../../lib/utils"

export function PageContainer({ className, children, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn("container mx-auto p-4 md:p-6 space-y-6 max-w-7xl", className)} {...props}>
      {children}
    </div>
  )
}
