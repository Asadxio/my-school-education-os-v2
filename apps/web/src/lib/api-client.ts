import { HTTP_HEADERS, DEFAULT_TENANT_ID, ApiResponse } from '@myschool/shared';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

export interface EnterpriseFetchOptions extends RequestInit {
  timeoutMs?: number;
  maxRetries?: number;
  tenantId?: string;
  requestId?: string;
}

export async function enterpriseFetch<T>(
  endpoint: string,
  options: EnterpriseFetchOptions = {}
): Promise<ApiResponse<T>> {
  const {
    timeoutMs = 8000,
    maxRetries = 2,
    tenantId = DEFAULT_TENANT_ID,
    requestId = `req_web_${Math.random().toString(36).substring(2, 11)}`,
    ...fetchOptions
  } = options;

  const headers = new Headers(fetchOptions.headers || {});
  headers.set(HTTP_HEADERS.TENANT_ID, tenantId);
  headers.set(HTTP_HEADERS.REQUEST_ID, requestId);
  headers.set('Content-Type', 'application/json');

  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('access_token');
    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }
  }

  const url = `${API_BASE_URL}${endpoint}`;

  let lastError: unknown = null;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(url, {
        ...fetchOptions,
        headers,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      const json = await response.json();
      if (response.ok) {
        if (json && typeof json === 'object' && 'success' in json && 'data' in json) {
          return json as ApiResponse<T>;
        }
        return {
          success: true,
          message: 'Success',
          data: json as T,
          error_code: null,
          request_id: requestId,
          timestamp: new Date().toISOString()
        };
      } else {
        return {
          success: false,
          message: typeof json === 'object' && json !== null && 'detail' in json ? String(json.detail) : 'API request failed',
          data: null,
          error_code: typeof json === 'object' && json !== null && 'error_code' in json ? String(json.error_code) : `HTTP_${response.status}`,
          request_id: requestId,
          timestamp: new Date().toISOString()
        };
      }
    } catch (err) {
      clearTimeout(timeoutId);
      lastError = err;

      // Do not retry on abort/timeout or on last attempt
      if (attempt === maxRetries) {
        break;
      }
      // Exponential backoff sleep before retry (100ms -> 200ms)
      await new Promise((resolve) => setTimeout(resolve, 100 * Math.pow(2, attempt)));
    }
  }

  return {
    success: false,
    message: `Network or server unavailable: ${String(lastError)}`,
    data: null,
    error_code: 'SYSTEM_003_SERVICE_UNAVAILABLE',
    request_id: requestId,
    timestamp: new Date().toISOString(),
  };
}
