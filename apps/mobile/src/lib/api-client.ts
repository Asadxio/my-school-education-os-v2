import { ApiResponse, DEFAULT_TENANT_ID } from '../shared/index';
import { ENV_CONFIG } from '../config/env';
import { offlineManager } from './offline-manager';
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface MobileRequestOptions extends Omit<RequestInit, 'headers'> {
  headers?: Record<string, string>;
  tenantId?: string;
  requestId?: string;
  timeoutMs?: number;
  retries?: number;
  allowOfflineQueue?: boolean;
}

function generateMobileRequestId(): string {
  const rand = Math.random().toString(36).substring(2, 10);
  return `req_mob_${Date.now()}_${rand}`;
}

export async function mobileEnterpriseFetch<T = unknown>(
  endpoint: string,
  options: MobileRequestOptions = {}
): Promise<ApiResponse<T>> {
  const {
    tenantId = DEFAULT_TENANT_ID,
    requestId = generateMobileRequestId(),
    timeoutMs = 10000,
    retries = 2,
    allowOfflineQueue = false,
    headers = {},
    ...rest
  } = options;

  const url = endpoint.startsWith('http')
    ? endpoint
    : `${ENV_CONFIG.apiBaseUrl}${endpoint}`;

  if (!offlineManager.isOnline() && allowOfflineQueue && rest.method && rest.method !== 'GET') {
    offlineManager.enqueueRequest({
      id: requestId,
      url,
      method: rest.method,
      payload: rest.body ? JSON.parse(rest.body as string) : undefined,
      timestamp: new Date().toISOString(),
      tenantId,
    });
  }

  let authorizationHeader: string | undefined = undefined;
  try {
    const token = await AsyncStorage.getItem('userToken');
    if (token) {
      authorizationHeader = `Bearer ${token}`;
    }
  } catch (e) {
    // Ignore storage errors
  }

  const mergedHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    'X-Tenant-ID': tenantId,
    'X-Request-ID': requestId,
    ...(authorizationHeader ? { 'Authorization': authorizationHeader } : {}),
    ...headers,
  };

  let attempt = 0;
  while (attempt <= retries) {
    const controller = new AbortController();
    const timeoutHandle = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(url, {
        ...rest,
        headers: mergedHeaders,
        signal: controller.signal,
      });

      clearTimeout(timeoutHandle);

      if (!response.ok) {
        throw new Error(`HTTP Error: ${response.status}`);
      }

      const rawJson = await response.json();
      return rawJson as ApiResponse<T>;
    } catch (error) {
      clearTimeout(timeoutHandle);
      attempt++;
      if (attempt > retries) {
        if (allowOfflineQueue && rest.method && rest.method !== 'GET') {
          try {
            offlineManager.enqueueRequest({
              id: requestId,
              url,
              method: rest.method,
              payload: rest.body ? JSON.parse(rest.body as string) : undefined,
              timestamp: new Date().toISOString(),
              tenantId,
            });
          } catch (e) {
            // Ignore parse errors
          }
        }
        return {
          success: false,
          message:
            error instanceof Error ? error.message : 'Mobile network error',
          data: null,
          error_code: 'ERR_MOBILE_NETWORK',
          request_id: requestId,
          timestamp: new Date().toISOString(),
        };
      }
      await new Promise((resolve) => setTimeout(resolve, Math.pow(2, attempt) * 200));
    }
  }

  return {
    success: false,
    message: 'Mobile fetch retry limit exceeded',
    data: null,
    error_code: 'ERR_MOBILE_RETRY_EXCEEDED',
    request_id: requestId,
    timestamp: new Date().toISOString(),
  };
}
