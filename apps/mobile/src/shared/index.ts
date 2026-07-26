/**
 * Inlined from @myschool/shared — design tokens for mobile app.
 * This avoids EAS monorepo resolution issues.
 */

export interface ColorTokens {
  primary: string;
  primaryHover: string;
  secondary: string;
  background: string;
  surface: string;
  surfaceGlass: string;
  textPrimary: string;
  textSecondary: string;
  border: string;
  success: string;
  warning: string;
  error: string;
}

export interface TypographyTokens {
  fontFamilySans: string;
  fontFamilyMono: string;
  fontSizeSm: string;
  fontSizeMd: string;
  fontSizeLg: string;
  fontSizeXl: string;
  fontSize2Xl: string;
  fontWeightNormal: number;
  fontWeightMedium: number;
  fontWeightBold: number;
}

export interface SpacingTokens {
  xs: string; sm: string; md: string; lg: string; xl: string; '2xl': string;
}

export interface RadiusTokens {
  sm: string; md: string; lg: string; full: string;
}

export interface ShadowTokens {
  sm: string; md: string; lg: string; xl: string;
}

export interface ElevationTokens {
  card: string; modal: string; dropdown: string;
}

export interface MotionTokens {
  durationFast: string; durationNormal: string; easingStandard: string;
}

export interface BreakpointTokens {
  sm: string; md: string; lg: string; xl: string; '2xl': string;
}

export interface ZIndexTokens {
  dropdown: number; sticky: number; fixed: number;
  modalBackdrop: number; modal: number; popover: number; toast: number;
}

export interface DesignSystemTokens {
  colors: ColorTokens;
  typography: TypographyTokens;
  spacing: SpacingTokens;
  radius: RadiusTokens;
  shadows: ShadowTokens;
  elevation: ElevationTokens;
  motion: MotionTokens;
  breakpoints: BreakpointTokens;
  zIndex: ZIndexTokens;
}

export const DARK_COLOR_TOKENS: ColorTokens = {
  primary: '#4F46E5', primaryHover: '#4338CA', secondary: '#06B6D4',
  background: '#0F172A', surface: '#1E293B', surfaceGlass: 'rgba(30, 41, 59, 0.85)',
  textPrimary: '#F8FAFC', textSecondary: '#94A3B8', border: '#334155',
  success: '#10B981', warning: '#F59E0B', error: '#EF4444',
};

export const LIGHT_COLOR_TOKENS: ColorTokens = {
  primary: '#4F46E5', primaryHover: '#4338CA', secondary: '#0891B2',
  background: '#F8FAFC', surface: '#FFFFFF', surfaceGlass: 'rgba(255, 255, 255, 0.85)',
  textPrimary: '#0F172A', textSecondary: '#475569', border: '#E2E8F0',
  success: '#059669', warning: '#D97706', error: '#DC2626',
};

export const DEFAULT_DESIGN_TOKENS: DesignSystemTokens = {
  colors: DARK_COLOR_TOKENS,
  typography: {
    fontFamilySans: 'Inter, system-ui, -apple-system, sans-serif',
    fontFamilyMono: 'JetBrains Mono, monospace',
    fontSizeSm: '0.875rem', fontSizeMd: '1rem', fontSizeLg: '1.125rem',
    fontSizeXl: '1.5rem', fontSize2Xl: '2.25rem',
    fontWeightNormal: 400, fontWeightMedium: 500, fontWeightBold: 700,
  },
  spacing: { xs: '0.25rem', sm: '0.5rem', md: '1rem', lg: '1.5rem', xl: '2rem', '2xl': '3rem' },
  radius: { sm: '0.375rem', md: '0.75rem', lg: '1rem', full: '9999px' },
  shadows: {
    sm: '0 1px 2px 0 rgba(0,0,0,0.05)', md: '0 4px 6px -1px rgba(0,0,0,0.1)',
    lg: '0 10px 15px -3px rgba(0,0,0,0.1)', xl: '0 20px 25px -5px rgba(0,0,0,0.15)',
  },
  elevation: {
    card: '0 10px 15px -3px rgba(0,0,0,0.4)',
    modal: '0 20px 25px -5px rgba(0,0,0,0.6)',
    dropdown: '0 4px 6px -1px rgba(0,0,0,0.3)',
  },
  motion: { durationFast: '150ms', durationNormal: '250ms', easingStandard: 'cubic-bezier(0.4, 0, 0.2, 1)' },
  breakpoints: { sm: '640px', md: '768px', lg: '1024px', xl: '1280px', '2xl': '1536px' },
  zIndex: { dropdown: 1000, sticky: 1020, fixed: 1030, modalBackdrop: 1040, modal: 1050, popover: 1060, toast: 1070 },
};

export const DEFAULT_TENANT_ID = '01901300-0000-7000-8000-000000000001';

export const HTTP_HEADERS = {
  TENANT_ID: 'X-Tenant-ID', REQUEST_ID: 'X-Request-ID',
  AUTHORIZATION: 'Authorization', DEPRECATION: 'Deprecation', SUNSET: 'Sunset',
} as const;

export interface ApiResponse<T = unknown> {
  success: boolean;
  message: string;
  data: T | null;
  error_code: string | null;
  request_id: string;
  timestamp: string;
}
