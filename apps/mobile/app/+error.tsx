import React from 'react';
import { ErrorScreen } from '../src/screens/ErrorScreen';
import { MobileTenantProvider } from '../src/context/MobileTenantContext';

export default function GlobalErrorRoute({
  error,
  retry,
}: {
  error: Error;
  retry: () => void;
}) {
  return (
    <MobileTenantProvider>
      <ErrorScreen error={error} resetError={retry} />
    </MobileTenantProvider>
  );
}
