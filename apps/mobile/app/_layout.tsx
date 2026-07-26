import React, { useState } from 'react';
import { Stack } from 'expo-router';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { MobileTenantProvider, useMobileTenant } from '../src/context/MobileTenantContext';
import { OfflineBanner } from '../src/components/offline/OfflineBanner';

function MobileRootNavigator() {
  const { tokens } = useMobileTenant();
  const [isOnline] = useState(true);

  return (
    <>
      <OfflineBanner isOnline={isOnline} pendingRequestsCount={0} />
      <Stack
        screenOptions={{
          headerStyle: {
            backgroundColor: tokens.colors.surface,
          },
          headerTintColor: tokens.colors.textPrimary,
          headerTitleStyle: {
            fontWeight: '700',
          },
          contentStyle: {
            backgroundColor: tokens.colors.background,
          },
        }}
      >
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="auth/login" options={{ headerShown: false }} />
        <Stack.Screen name="attendance/index" options={{ title: 'Attendance' }} />
        <Stack.Screen name="homework/index" options={{ title: 'Homework' }} />
        <Stack.Screen name="assignments/index" options={{ title: 'Assignments' }} />
        <Stack.Screen name="fees/index" options={{ title: 'Fees' }} />
        <Stack.Screen name="results/index" options={{ title: 'Results' }} />
        <Stack.Screen name="offline/index" options={{ title: 'Offline Sync' }} />
        <Stack.Screen name="users/index" options={{ title: 'Users' }} />
        <Stack.Screen name="schools/index" options={{ title: 'Schools' }} />
        <Stack.Screen name="teachers/index" options={{ title: 'Teachers' }} />
        <Stack.Screen name="students/index" options={{ title: 'Students' }} />
        <Stack.Screen name="timetable/index" options={{ title: 'Timetable' }} />
        <Stack.Screen name="exams/index" options={{ title: 'Exams' }} />
        <Stack.Screen name="reports/index" options={{ title: 'Reports' }} />
        <Stack.Screen name="library/index" options={{ title: 'Library' }} />
        <Stack.Screen name="settings/index" options={{ title: 'Settings' }} />
        <Stack.Screen name="announcements/index" options={{ title: 'Announcements' }} />
        <Stack.Screen name="classes/index" options={{ title: 'Classes' }} />
        <Stack.Screen name="child-switching/index" options={{ title: 'Child Switch' }} />
        <Stack.Screen name="communication/index" options={{ title: 'Messages' }} />
        <Stack.Screen name="+not-found" options={{ title: 'Not Found' }} />
      </Stack>
    </>
  );
}

export default function Layout() {
  return (
    <SafeAreaProvider>
      <MobileTenantProvider>
        <MobileRootNavigator />
      </MobileTenantProvider>
    </SafeAreaProvider>
  );
}
