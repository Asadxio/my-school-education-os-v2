import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../context/MobileTenantContext';
import { Button } from '../components/ui';

export function ErrorScreen({
  error,
  resetError,
}: {
  error: Error;
  resetError: () => void;
}) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={[styles.container, { backgroundColor: tokens.colors.background }]}
      accessible={true}
      accessibilityRole="alert"
    >
      <Text
        style={[styles.title, { color: tokens.colors.error }]}
        allowFontScaling={true}
      >
        Unexpected Enterprise Error
      </Text>
      <Text
        style={[styles.message, { color: tokens.colors.textSecondary }]}
        allowFontScaling={true}
      >
        {error.message || 'An unexpected error occurred in the mobile runtime.'}
      </Text>
      <Button title="Recover & Reload" onPress={resetError} variant="primary" />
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
    fontSize: 20,
    fontWeight: '700',
    marginBottom: 12,
  },
  message: {
    fontSize: 14,
    textAlign: 'center',
    marginBottom: 24,
  },
});
