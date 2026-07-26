import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileAvatarProps {
  name: string;
  size?: number;
  testID?: string;
}

export function Avatar({ name, size = 40, testID }: MobileAvatarProps) {
  const { tokens } = useMobileTenant();

  const getInitials = (str: string): string => {
    const parts = str.trim().split(/\s+/);
    if (parts.length === 0 || !parts[0]) return 'EA';
    if (parts.length === 1) return parts[0].substring(0, 2).toUpperCase();
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  };

  return (
    <View
      style={[
        styles.container,
        {
          width: size,
          height: size,
          borderRadius: size / 2,
          backgroundColor: tokens.colors.primary,
        },
      ]}
      accessible={true}
      accessibilityRole="image"
      accessibilityLabel={`Avatar for ${name}`}
      testID={testID}
    >
      <Text
        style={[
          styles.text,
          { fontSize: size * 0.4 },
        ]}
        allowFontScaling={true}
      >
        {getInitials(name)}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  text: {
    color: '#FFFFFF',
    fontWeight: '700',
  },
});
