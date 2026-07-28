export interface NavigationItem {
  id: string;
  label: string;
  href: string;
  icon?: string;
  badge?: string;
  disabled?: boolean;
}

export interface MenuSection {
  id: string;
  sectionTitle: string;
  items: NavigationItem[];
}

export interface BreadcrumbItem {
  label: string;
  href: string;
  current?: boolean;
}

export const ENTERPRISE_FOUNDATION_NAVIGATION: MenuSection[] = [
  {
    id: 'foundation',
    sectionTitle: 'Platform Foundation',
    items: [
      { id: 'dashboard', label: 'Foundation Dashboard', href: '/', icon: 'layout' },
      { id: 'diagnostics', label: 'Platform Diagnostics', href: '#diagnostics', icon: 'pulse' },
      { id: 'design-tokens', label: 'Design Token Sandbox', href: '#tokens', icon: 'palette' },
      { id: 'component-showcase', label: 'Component Foundation', href: '#components', icon: 'components' },
    ],
  },
  {
    id: 'enterprise-specs',
    sectionTitle: 'Enterprise Architecture',
    items: [
      { id: 'multi-tenant', label: 'Multi-Tenant Sandbox', href: '#tenant', badge: 'v1.2' },
      { id: 'i18n-rtl', label: 'Internationalization (RTL/LTR)', href: '#i18n' },
      { id: 'accessibility', label: 'Accessibility (WCAG AA)', href: '#wcag' },
    ],
  },
];

export function getBreadcrumbs(pathname: string): BreadcrumbItem[] {
  const segments = pathname.split('/').filter(Boolean);
  const breadcrumbs: BreadcrumbItem[] = [{ label: 'Enterprise Platform', href: '/' }];

  let currentPath = '';
  segments.forEach((segment, idx) => {
    currentPath += `/${segment}`;
    const isCurrent = idx === segments.length - 1;
    const formattedLabel = segment
      .replace(/-/g, ' ')
      .replace(/\b\w/g, (char) => char.toUpperCase());

    breadcrumbs.push({
      label: formattedLabel,
      href: currentPath,
      current: isCurrent,
    });
  });

  if (breadcrumbs.length === 1) {
    breadcrumbs[0].current = true;
  }

  return breadcrumbs;
}
