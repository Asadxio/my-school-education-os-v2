import React, { ReactNode } from 'react';
import { View, StyleSheet, ViewStyle } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileCardProps {
  children: ReactNode;
  style?: ViewStyle;
  testID?: string;
}

export function Card({ children, style, testID }: MobileCardProps) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={[
        styles.card,
        {
          backgroundColor: tokens.colors.surface,
          borderColor: tokens.colors.border,
        },
        style,
      ]}
      testID={testID}
      accessible={false}
    >
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderWidth: 1,
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
  },
});
