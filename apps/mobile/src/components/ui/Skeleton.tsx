import React from 'react';
import { View, StyleSheet, DimensionValue } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileSkeletonProps {
  width?: DimensionValue;
  height?: DimensionValue;
  borderRadius?: number;
  testID?: string;
}

export function Skeleton({
  width = '100%',
  height = 20,
  borderRadius = 6,
  testID,
}: MobileSkeletonProps) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={[
        styles.skeleton,
        {
          width,
          height,
          borderRadius,
          backgroundColor: tokens.colors.border,
        },
      ]}
      testID={testID}
      accessible={true}
      accessibilityRole="none"
      accessibilityLabel="Loading skeleton placeholder"
    />
  );
}

const styles = StyleSheet.create({
  skeleton: {
    opacity: 0.5,
  },
});
