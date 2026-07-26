import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../context/MobileTenantContext';
import { Button } from '../components/ui';

export function OfflineScreen({ onRetry }: { onRetry: () => void }) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={[styles.container, { backgroundColor: tokens.colors.background }]}
      accessible={true}
      accessibilityRole="alert"
    >
      <Text
        style={[styles.title, { color: tokens.colors.warning }]}
        allowFontScaling={true}
      >
        No Internet Connection
      </Text>
      <Text
        style={[styles.subtitle, { color: tokens.colors.textSecondary }]}
        allowFontScaling={true}
      >
        You are currently offline. Check your connectivity or work with cached local data.
      </Text>
      <Button title="Retry Connection" onPress={onRetry} variant="primary" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  title: {
    fontSize: 22,
    fontWeight: '700',
    marginBottom: 12,
  },
  subtitle: {
    fontSize: 15,
    textAlign: 'center',
    marginBottom: 24,
  },
});
