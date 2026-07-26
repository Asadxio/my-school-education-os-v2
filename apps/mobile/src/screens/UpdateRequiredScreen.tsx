import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../context/MobileTenantContext';
import { Button } from '../components/ui';

export function UpdateRequiredScreen({ onUpdate }: { onUpdate: () => void }) {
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
        Update Required
      </Text>
      <Text
        style={[styles.subtitle, { color: tokens.colors.textSecondary }]}
        allowFontScaling={true}
      >
        A new enterprise release is required to access your tenant. Please update to continue.
      </Text>
      <Button title="Update Now" onPress={onUpdate} variant="primary" />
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
