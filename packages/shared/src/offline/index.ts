/**
 * Offline Sync & Conflict Resolution Foundation Contracts
 */

export interface OfflineSyncQueueItem {
  id: string;
  tenant_id: string;
  operation: 'CREATE' | 'UPDATE' | 'DELETE';
  entity_type: string;
  payload: Record<string, unknown>;
  timestamp: string; // ISO 8601 UTC
  retry_count: number;
}

export interface ConflictResolutionStrategy {
  strategy: 'LAST_WRITE_WINS' | 'SERVER_WINS' | 'CLIENT_WINS' | 'MANUAL';
}
