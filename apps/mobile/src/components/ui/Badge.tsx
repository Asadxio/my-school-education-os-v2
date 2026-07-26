import React, { ReactNode } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileBadgeProps {
  children: ReactNode;
  variant?: 'primary' | 'success' | 'warning' | 'error';
  testID?: string;
}

export function Badge({
  children,
  variant = 'primary',
  testID,
}: MobileBadgeProps) {
  const { tokens } = useMobileTenant();

  const getColors = () => {
    switch (variant) {
      case 'success':
        return { bg: 'rgba(16, 185, 129, 0.15)', fg: tokens.colors.success };
      case 'warning':
        return { bg: 'rgba(245, 158, 11, 0.15)', fg: tokens.colors.warning };
      case 'error':
        return { bg: 'rgba(239, 68, 68, 0.15)', fg: tokens.colors.error };
      case 'primary':
      default:
        return { bg: 'rgba(59, 130, 246, 0.15)', fg: tokens.colors.primary };
    }
  };

  const palette = getColors();

  return (
    <View
      style={[styles.badge, { backgroundColor: palette.bg }]}
      testID={testID}
      accessible={true}
      accessibilityRole="text"
    >
      <Text
        style={[styles.text, { color: palette.fg }]}
        allowFontScaling={true}
      >
        {children}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    alignSelf: 'flex-start',
  },
  text: {
    fontSize: 12,
    fontWeight: '700',
  },
});
