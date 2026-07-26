/**
 * Enterprise standard HTTP Headers & System Constants
 */

export const HTTP_HEADERS = {
  TENANT_ID: 'X-Tenant-ID',
  REQUEST_ID: 'X-Request-ID',
  AUTHORIZATION: 'Authorization',
  DEPRECATION: 'Deprecation',
  SUNSET: 'Sunset',
} as const;

export const DEFAULT_TENANT_ID = '01901300-0000-7000-8000-000000000001';
