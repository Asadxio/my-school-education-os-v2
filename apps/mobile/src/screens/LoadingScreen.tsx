import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../context/MobileTenantContext';
import { Spinner, Skeleton } from '../components/ui';

export function LoadingScreen({ message = 'Loading Enterprise Mobile Foundation...' }: { message?: string }) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={[styles.container, { backgroundColor: tokens.colors.background }]}
      accessible={true}
      accessibilityRole="summary"
    >
      <Spinner size="large" color={tokens.colors.primary} />
      <Text
        style={[styles.text, { color: tokens.colors.textPrimary }]}
        allowFontScaling={true}
      >
        {message}
      </Text>
      <View style={styles.skeletons}>
        <Skeleton height={30} width="80%" />
        <Skeleton height={20} width="60%" />
      </View>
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
  text: {
    fontSize: 16,
    fontWeight: '600',
    marginTop: 16,
    marginBottom: 24,
  },
  skeletons: {
    width: '100%',
    alignItems: 'center',
    gap: 12,
  },
});
