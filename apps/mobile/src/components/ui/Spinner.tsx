import React from 'react';
import { ActivityIndicator, View, StyleSheet } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileSpinnerProps {
  size?: 'small' | 'large';
  color?: string;
  testID?: string;
}

export function Spinner({ size = 'large', color, testID }: MobileSpinnerProps) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={styles.container}
      accessible={true}
      accessibilityRole="progressbar"
      accessibilityLabel="Loading"
      testID={testID}
    >
      <ActivityIndicator
        size={size}
        color={color || tokens.colors.primary}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
