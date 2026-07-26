"use client"

import * as React from "react"

export type AppRole =
  | "superadmin"
  | "principal"
  | "teacher"
  | "parent"
  | "student"

export interface PermissionGuardProps {
  /** Roles that are allowed to see the children */
  allowedRoles: AppRole[]
  /** User's current role */
  userRole?: string
  /**
   * What to render when access is denied.
   * Defaults to null (render nothing).
   */
  fallback?: React.ReactNode
  children: React.ReactNode
}

/**
 * PermissionGuard — RBAC gate component.
 *
 * Renders children only if `userRole` is in `allowedRoles`.
 * Superadmin always bypasses.
 *
 * Usage:
 *   <PermissionGuard allowedRoles={["superadmin", "principal"]} userRole={user.role}>
 *     <DeleteButton />
 *   </PermissionGuard>
 */
export function PermissionGuard({
  allowedRoles,
  userRole,
  fallback = null,
  children,
}: PermissionGuardProps) {
  // Superadmin always has access
  if (userRole === "superadmin") return <>{children}</>

  // Check role membership
  if (!userRole || !allowedRoles.includes(userRole as AppRole)) {
    return <>{fallback}</>
  }

  return <>{children}</>
}

/**
 * usePermission — hook-based RBAC check.
 *
 * Usage:
 *   const canDelete = usePermission(["superadmin", "principal"], user.role)
 */
export function usePermission(allowedRoles: AppRole[], userRole?: string): boolean {
  if (userRole === "superadmin") return true
  if (!userRole) return false
  return allowedRoles.includes(userRole as AppRole)
}
