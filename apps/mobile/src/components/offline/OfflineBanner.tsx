import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface OfflineBannerProps {
  isOnline: boolean;
  pendingRequestsCount?: number;
}

export function OfflineBanner({
  isOnline,
  pendingRequestsCount = 0,
}: OfflineBannerProps) {
  const { tokens } = useMobileTenant();

  if (isOnline) return null;

  return (
    <View
      style={[styles.container, { backgroundColor: tokens.colors.warning }]}
      accessible={true}
      accessibilityRole="alert"
      accessibilityLiveRegion="assertive"
    >
      <Text style={styles.text} allowFontScaling={true}>
        OFFLINE MODE — {pendingRequestsCount} request(s) queued for sync.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingVertical: 8,
    paddingHorizontal: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  text: {
    color: '#000000',
    fontSize: 13,
    fontWeight: '700',
  },
});
