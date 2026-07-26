import React from 'react';
import { View, StyleSheet } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileDividerProps {
  testID?: string;
}

export function Divider({ testID }: MobileDividerProps) {
  const { tokens } = useMobileTenant();

  return (
    <View
      style={[
        styles.divider,
        { backgroundColor: tokens.colors.border },
      ]}
      testID={testID}
      accessible={false}
    />
  );
}

const styles = StyleSheet.create({
  divider: {
    height: 1,
    width: '100%',
    marginVertical: 12,
  },
});
