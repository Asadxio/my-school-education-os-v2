/**
 * Shared API response types for the Education OS frontend.
 * All API service functions return these typed responses.
 */

export interface ApiResponse<T> {
  success: boolean
  data: T | null
  message: string
  error_code: string | null
  request_id?: string
  timestamp?: string
}

/** Paginated list response envelope used by /search and list endpoints */
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  skip: number
  limit: number
  has_more: boolean
}

/** Generic list query params */
export interface ListParams {
  skip?: number
  limit?: number
  q?: string
  [key: string]: string | number | boolean | undefined
}

/** Common mutation result shape */
export interface MutationResult<T> {
  data: T | null
  error: string | null
}

/** Minimal audit log entry emitted by mutations */
export interface AuditEntry {
  action: string
  entity: string
  entity_id: string
  timestamp: string
  user_id?: string
  metadata?: Record<string, unknown>
}
