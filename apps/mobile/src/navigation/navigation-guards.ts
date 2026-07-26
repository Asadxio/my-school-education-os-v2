import { MobileRouteConfig } from './route-registry';

export interface GuardEvaluationContext {
  tenantId: string;
  isAuthenticated: boolean;
  userRole?: 'SUPER_ADMIN' | 'TENANT_ADMIN' | 'USER';
}

export function evaluateMobileNavigationGuard(
  route: MobileRouteConfig,
  context: GuardEvaluationContext
): { allowed: boolean; redirectPath?: string } {
  if (route.isPublic) {
    return { allowed: true };
  }

  if (!context.isAuthenticated) {
    return { allowed: false, redirectPath: '/' };
  }

  if (route.requiredRole && context.userRole !== route.requiredRole) {
    return { allowed: false, redirectPath: '/' };
  }

  return { allowed: true };
}
