import React, { createContext, useContext, useState, useEffect, ReactNode } from "react";

import { ENV_CONFIG } from "../config/env";

export interface BrandConfig {
  appName: string;
  shortName: string;
  logoUrl: string;
  darkLogoUrl: string;
  faviconUrl: string;
  splashScreenUrl: string;
  primaryColor: string;
  secondaryColor: string;
  accentColor: string;
  typography: string;
  lightTheme: any;
  darkTheme: any;
}

export interface BrandContextState {
  brand: BrandConfig;
  loading: boolean;
  refreshBrand: (tenantId?: string) => Promise<void>;
}

const defaultBrand: BrandConfig = {
  appName: "Education OS",
  shortName: "EdOS",
  logoUrl: "",
  darkLogoUrl: "",
  faviconUrl: "",
  splashScreenUrl: "",
  primaryColor: "#4F46E5",
  secondaryColor: "#06B6D4",
  accentColor: "#F59E0B",
  typography: "System",
  lightTheme: {},
  darkTheme: {},
};

const BrandContext = createContext<BrandContextState | undefined>(undefined);

export function BrandProvider({ children }: { children: ReactNode }) {
  const [brand, setBrand] = useState<BrandConfig>(defaultBrand);
  const [loading, setLoading] = useState(true);

  const refreshBrand = async (tenantId?: string) => {
    try {
      setLoading(true);
      // Construct dynamic API query
      const url = `${ENV_CONFIG.apiBaseUrl}/api/v1/branding/resolve${tenantId ? `?tenant_id=${tenantId}` : ""}`;
      const response = await fetch(url);
      if (response.ok) {
        const data = await response.json();
        setBrand({
          appName: data.app_name || defaultBrand.appName,
          shortName: data.short_name || defaultBrand.shortName,
          logoUrl: data.logo_url || "",
          darkLogoUrl: data.dark_logo_url || "",
          faviconUrl: data.favicon_url || "",
          splashScreenUrl: data.splash_screen_url || "",
          primaryColor: data.primary_color || defaultBrand.primaryColor,
          secondaryColor: data.secondary_color || defaultBrand.secondaryColor,
          accentColor: data.accent_color || defaultBrand.accentColor,
          typography: data.typography || defaultBrand.typography,
          lightTheme: data.light_theme || {},
          darkTheme: data.dark_theme || {},
        });
      }
    } catch (error) {
      console.warn("Could not fetch runtime branding configuration:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshBrand();
  }, []);

  return (
    <BrandContext.Provider value={{ brand, loading, refreshBrand }}>
      {children}
    </BrandContext.Provider>
  );
}

export function useBrand() {
  const context = useContext(BrandContext);
  if (!context) {
    throw new Error("useBrand must be used within a BrandProvider");
  }
  return context;
}
