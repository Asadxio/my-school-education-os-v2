/**
 * Four-Tier Configuration Cascade Interfaces & Feature Flag targeting rules.
 */

export interface FeatureFlagRule {
  key: string;
  enabled: boolean;
  rollout_percentage: number; // 0 - 100
  subscription_plan: string[] | null;
  country: string[] | null;
  tenant: string[] | null;
  expiration_date: string | null; // ISO 8601 UTC
}

export interface EnvironmentConfiguration {
  environment: 'development' | 'staging' | 'production';
  api_base_url: string;
  log_level: 'DEBUG' | 'INFO' | 'WARN' | 'ERROR';
}

export interface PlatformConfiguration {
  default_locale: string;
  default_timezone: string;
  rate_limit_per_minute: number;
  feature_flags: Record<string, FeatureFlagRule>;
}

export interface TenantConfiguration {
  tenant_id: string;
  school_name: string;
  custom_domain: string | null;
  timezone: string;
  locale: string;
  theme_override: Record<string, string> | null;
}

export interface UserPreferences {
  user_id: string;
  theme_mode: 'light' | 'dark' | 'system';
  locale: string;
  notification_channels: ('email' | 'sms' | 'push')[];
}
