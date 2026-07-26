import React from 'react';
import { render } from '@testing-library/react-native';
import { MobileTenantProvider } from '../context/MobileTenantContext';
import { Button, Input, Badge } from '../components/ui';
import { OfflineBanner } from '../components/offline/OfflineBanner';
import { evaluateMobileNavigationGuard } from '../navigation/navigation-guards';
import { ENTERPRISE_MOBILE_ROUTES } from '../navigation/route-registry';

describe('Sprint 1.4 — Enterprise Mobile Foundation Test Suite', () => {
  test('Button renders with proper accessibilityRole and label', () => {
    const { getByRole } = render(
      <MobileTenantProvider>
        <Button title="Save Settings" onPress={() => {}} />
      </MobileTenantProvider>
    );

    const btn = getByRole('button');
    expect(btn).toBeTruthy();
  });

  test('Input renders error alert dynamically', () => {
    const { getByText } = render(
      <MobileTenantProvider>
        <Input label="School Code" error="Invalid school code" />
      </MobileTenantProvider>
    );

    expect(getByText('Invalid school code')).toBeTruthy();
  });

  test('Badge displays correct status text', () => {
    const { getByText } = render(
      <MobileTenantProvider>
        <Badge variant="success">ONLINE</Badge>
      </MobileTenantProvider>
    );

    expect(getByText('ONLINE')).toBeTruthy();
  });

  test('OfflineBanner appears only when offline', () => {
    const { getByText, rerender, queryByText } = render(
      <MobileTenantProvider>
        <OfflineBanner isOnline={false} pendingRequestsCount={3} />
      </MobileTenantProvider>
    );

    expect(
      getByText('OFFLINE MODE — 3 request(s) queued for sync.')
    ).toBeTruthy();

    rerender(
      <MobileTenantProvider>
        <OfflineBanner isOnline={true} pendingRequestsCount={0} />
      </MobileTenantProvider>
    );

    expect(
      queryByText('OFFLINE MODE — 3 request(s) queued for sync.')
    ).toBeNull();
  });

  test('Navigation Guard evaluates public routes correctly', () => {
    const res = evaluateMobileNavigationGuard(ENTERPRISE_MOBILE_ROUTES.HOME, {
      tenantId: '01901300-1111-7000-8000-000000000001',
      isAuthenticated: false,
    });
    expect(res.allowed).toBe(true);
  });
});
