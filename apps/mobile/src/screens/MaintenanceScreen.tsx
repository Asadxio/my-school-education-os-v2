import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../context/MobileTenantContext';
import { Card } from '../components/ui';

export function MaintenanceScreen() {
  const { tokens, schoolName } = useMobileTenant();

  return (
    <View
      style={[styles.container, { backgroundColor: tokens.colors.background }]}
      accessible={true}
      accessibilityRole="summary"
    >
      <Card>
        <Text
          style={[styles.title, { color: tokens.colors.warning }]}
          allowFontScaling={true}
        >
          Scheduled Maintenance
        </Text>
        <Text
          style={[styles.subtitle, { color: tokens.colors.textPrimary }]}
          allowFontScaling={true}
        >
          {schoolName} platform is currently undergoing scheduled enterprise maintenance. We will return shortly.
        </Text>
      </Card>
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
  subtitle: {
    fontSize: 15,
    lineHeight: 22,
  },
});
