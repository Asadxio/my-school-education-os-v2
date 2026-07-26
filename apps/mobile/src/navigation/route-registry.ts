export interface MobileRouteConfig {
  id: string;
  name: string;
  path: string;
  isPublic: boolean;
  requiredRole?: 'SUPER_ADMIN' | 'TENANT_ADMIN' | 'USER';
}

export const ENTERPRISE_MOBILE_ROUTES: Record<string, MobileRouteConfig> = {
  HOME: {
    id: 'mob-route-home',
    name: 'Home',
    path: '/',
    isPublic: true,
  },
  SETTINGS: {
    id: 'mob-route-settings',
    name: 'Settings',
    path: '/settings',
    isPublic: true,
  },
  DIAGNOSTICS: {
    id: 'mob-route-diagnostics',
    name: 'Diagnostics',
    path: '/diagnostics',
    isPublic: true,
  },
};

export const MOBILE_DEEP_LINK_SCHEME = 'myschool://';
