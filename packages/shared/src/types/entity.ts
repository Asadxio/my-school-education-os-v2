/**
 * Base enterprise entity contract.
 * All domain entities must implement these mandatory fields.
 */
export interface BaseEntity {
  id: string;              // UUIDv7
  tenant_id: string;       // UUIDv7
  created_at: string;      // ISO 8601 UTC
  updated_at: string;      // ISO 8601 UTC
  created_by: string | null;
  updated_by: string | null;
  version: number;         // Optimistic locking counter
  deleted_at: string | null;
  deleted_by: string | null;
  delete_reason: string | null;
}
