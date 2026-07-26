export interface MobileEnvironmentConfig {
  env: 'development' | 'staging' | 'production';
  apiBaseUrl: string;
  defaultTenantId: string;
  appVersion: string;
}

export const ENV_CONFIG: MobileEnvironmentConfig = {
  env: (process.env.EXPO_PUBLIC_ENV as MobileEnvironmentConfig['env']) || 'development',
  apiBaseUrl: process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000',
  defaultTenantId: process.env.EXPO_PUBLIC_DEFAULT_TENANT_ID || '01901300-1111-7000-8000-000000000001',
  appVersion: '1.0.0',
};
