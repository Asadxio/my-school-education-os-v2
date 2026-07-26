import React, {
  createContext,
  useContext,
  useState,
  useCallback,
  ReactNode,
} from 'react';
import { useColorScheme, I18nManager } from 'react-native';
import {
  DEFAULT_DESIGN_TOKENS,
  DARK_COLOR_TOKENS,
  LIGHT_COLOR_TOKENS,
  DesignSystemTokens,
  DEFAULT_TENANT_ID,
} from '../shared/index';

export type MobileThemeMode = 'light' | 'dark' | 'auto';
export type MobileLocale = 'en' | 'ar';
export type MobileDirection = 'ltr' | 'rtl';

export interface MobileTenantContextState {
  tenantId: string;
  schoolName: string;
  themeMode: MobileThemeMode;
  locale: MobileLocale;
  direction: MobileDirection;
  tokens: DesignSystemTokens;
  switchTenant: (id: string, name: string, primaryColor?: string) => void;
  setThemeMode: (mode: MobileThemeMode) => void;
  switchLocale: (newLocale: MobileLocale) => void;
}

const MobileTenantContext = createContext<MobileTenantContextState | undefined>(
  undefined
);

export function MobileTenantProvider({ children }: { children: ReactNode }) {
  const systemColorScheme = useColorScheme();
  const [tenantId, setTenantId] = useState<string>(DEFAULT_TENANT_ID);
  const [schoolName, setSchoolName] = useState<string>(
    'Enterprise Academy Global'
  );
  const [themeMode, setThemeModeState] = useState<MobileThemeMode>('dark');
  const [locale, setLocaleState] = useState<MobileLocale>('en');
  const [direction, setDirectionState] = useState<MobileDirection>('ltr');
  const [customPrimaryColor, setCustomPrimaryColor] = useState<
    string | undefined
  >(undefined);

  const resolveIsDark = (mode: MobileThemeMode): boolean => {
    if (mode === 'dark') return true;
    if (mode === 'light') return false;
    return systemColorScheme === 'dark';
  };

  const isDark = resolveIsDark(themeMode);
  const baseColors = isDark ? DARK_COLOR_TOKENS : LIGHT_COLOR_TOKENS;

  const tokens: DesignSystemTokens = {
    ...DEFAULT_DESIGN_TOKENS,
    colors: {
      ...baseColors,
      primary: customPrimaryColor || baseColors.primary,
    },
  };

  const switchTenant = useCallback(
    (id: string, name: string, primaryColor?: string) => {
      setTenantId(id);
      setSchoolName(name);
      setCustomPrimaryColor(primaryColor);
    },
    []
  );

  const setThemeMode = useCallback((mode: MobileThemeMode) => {
    setThemeModeState(mode);
  }, []);

  const switchLocale = useCallback((newLocale: MobileLocale) => {
    setLocaleState(newLocale);
    const newDir: MobileDirection = newLocale === 'ar' ? 'rtl' : 'ltr';
    setDirectionState(newDir);
    if (I18nManager.isRTL !== (newLocale === 'ar')) {
      I18nManager.forceRTL(newLocale === 'ar');
    }
  }, []);

  return (
    <MobileTenantContext.Provider
      value={{
        tenantId,
        schoolName,
        themeMode,
        locale,
        direction,
        tokens,
        switchTenant,
        setThemeMode,
        switchLocale,
      }}
    >
      {children}
    </MobileTenantContext.Provider>
  );
}

export function useMobileTenant(): MobileTenantContextState {
  const context = useContext(MobileTenantContext);
  if (!context) {
    throw new Error(
      'useMobileTenant must be used within a MobileTenantProvider'
    );
  }
  return context;
}
