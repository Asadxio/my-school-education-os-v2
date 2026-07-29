export interface QueuedRequest {
  id: string;
  url: string;
  method: string;
  payload?: unknown;
  timestamp: string;
  tenantId: string;
}

export interface OfflineCacheEntry<T> {
  key: string;
  data: T;
  cachedAt: string;
  ttlSeconds: number;
}

class MobileOfflineManager {
  private onlineStatus: boolean = true;
  private requestQueue: QueuedRequest[] = [];
  private memoryCache: Map<string, OfflineCacheEntry<unknown>> = new Map();

  public setOnlineStatus(status: boolean): void {
    this.onlineStatus = status;
  }

  public isOnline(): boolean {
    return this.onlineStatus;
  }

  public enqueueRequest(request: QueuedRequest): void {
    this.requestQueue.push(request);
  }

  public getQueue(): QueuedRequest[] {
    return [...this.requestQueue];
  }

  public clearQueue(): void {
    this.requestQueue = [];
  }

  public setCache<T>(key: string, data: T, ttlSeconds = 3600): void {
    this.memoryCache.set(key, {
      key,
      data,
      cachedAt: new Date().toISOString(),
      ttlSeconds,
    });
  }

  public getCache<T>(key: string): T | null {
    const entry = this.memoryCache.get(key) as OfflineCacheEntry<T> | undefined;
    if (!entry) return null;

    const elapsedMs =
      Date.now() - new Date(entry.cachedAt).getTime();
    if (elapsedMs > entry.ttlSeconds * 1000) {
      this.memoryCache.delete(key);
      return null;
    }
    return entry.data;
  }

  public async syncPendingQueue(): Promise<number> {
    if (!this.onlineStatus || this.requestQueue.length === 0) {
      return 0;
    }
    
    let syncedCount = 0;
    const failedQueue: QueuedRequest[] = [];
    
    for (const req of this.requestQueue) {
      try {
        const response = await fetch(req.url, {
          method: req.method,
          headers: {
            'Content-Type': 'application/json',
            'X-Tenant-ID': req.tenantId,
            'X-Request-ID': req.id,
          },
          body: req.payload ? JSON.stringify(req.payload) : undefined,
        });
        
        if (response.ok) {
          syncedCount++;
        } else {
          // If server returns error, keep it for retry unless it's a client bad request (e.g. 400)
          if (response.status >= 500 || response.status === 429) {
            failedQueue.push(req);
          } else {
            // Drop client errors but count as processed
            syncedCount++;
          }
        }
      } catch (error) {
        // Network error during replay, keep in queue
        failedQueue.push(req);
      }
    }
    
    this.requestQueue = failedQueue;
    return syncedCount;
  }
}

export const offlineManager = new MobileOfflineManager();
