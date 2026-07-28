export interface MobileStartupMetrics {
  appLaunchTimestamp: number;
  firstRenderDurationMs?: number;
  bundleLoadDurationMs?: number;
}

class MobilePerformanceMonitor {
  private metrics: MobileStartupMetrics = {
    appLaunchTimestamp: Date.now(),
  };

  public recordFirstRender(): number {
    const duration = Date.now() - this.metrics.appLaunchTimestamp;
    this.metrics.firstRenderDurationMs = duration;
    return duration;
  }

  public getMetrics(): MobileStartupMetrics {
    return { ...this.metrics };
  }
}

export const mobilePerformanceMonitor = new MobilePerformanceMonitor();

/**
 * Image optimization configuration token for mobile assets
 */
export const MOBILE_IMAGE_CONFIG = {
  defaultQuality: 0.85,
  cachePolicy: 'memory-disk' as const,
  fadeDurationMs: 200,
};
