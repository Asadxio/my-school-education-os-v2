import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useRouter } from 'expo-router';
import { useMobileTenant } from '../src/context/MobileTenantContext';
import { Button } from '../src/components/ui';

export default function NotFoundScreen() {
  const { tokens } = useMobileTenant();
  const router = useRouter();

  return (
    <View
      style={[styles.container, { backgroundColor: tokens.colors.background }]}
      accessible={true}
      accessibilityRole="alert"
    >
      <Text
        style={[styles.title, { color: tokens.colors.textPrimary }]}
        allowFontScaling={true}
      >
        Route Not Found (404)
      </Text>
      <Text
        style={[styles.subtitle, { color: tokens.colors.textSecondary }]}
        allowFontScaling={true}
      >
        This mobile screen does not exist in the enterprise route registry.
      </Text>
      <Button
        title="Return Home"
        onPress={() => router.replace('/')}
        variant="primary"
      />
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
    fontSize: 14,
    textAlign: 'center',
    marginBottom: 24,
  },
});
