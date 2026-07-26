import React from 'react';
import {
  TouchableOpacity,
  Text,
  ActivityIndicator,
  StyleSheet,
  ViewStyle,
  TextStyle,
} from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileButtonProps {
  title: string;
  onPress: () => void;
  variant?: 'primary' | 'secondary' | 'outline' | 'danger';
  isLoading?: boolean;
  disabled?: boolean;
  accessibilityHint?: string;
  testID?: string;
}

export function Button({
  title,
  onPress,
  variant = 'primary',
  isLoading = false,
  disabled = false,
  accessibilityHint,
  testID,
}: MobileButtonProps) {
  const { tokens } = useMobileTenant();

  const getContainerStyle = (): ViewStyle => {
    const base: ViewStyle = {
      paddingVertical: 12,
      paddingHorizontal: 16,
      borderRadius: 8,
      alignItems: 'center',
      justifyContent: 'center',
      flexDirection: 'row',
      opacity: disabled || isLoading ? 0.6 : 1,
    };

    switch (variant) {
      case 'secondary':
        return { ...base, backgroundColor: tokens.colors.surface };
      case 'outline':
        return {
          ...base,
          backgroundColor: 'transparent',
          borderWidth: 1,
          borderColor: tokens.colors.border,
        };
      case 'danger':
        return { ...base, backgroundColor: tokens.colors.error };
      case 'primary':
      default:
        return { ...base, backgroundColor: tokens.colors.primary };
    }
  };

  const getTextStyle = (): TextStyle => {
    return {
      fontSize: 15,
      fontWeight: '600',
      color: variant === 'outline' ? tokens.colors.textPrimary : '#FFFFFF',
    };
  };

  return (
    <TouchableOpacity
      style={getContainerStyle()}
      onPress={onPress}
      disabled={disabled || isLoading}
      accessible={true}
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityHint={accessibilityHint}
      accessibilityState={{ disabled: disabled || isLoading, busy: isLoading }}
      testID={testID}
      activeOpacity={0.8}
    >
      {isLoading ? (
        <ActivityIndicator
          size="small"
          color={variant === 'outline' ? tokens.colors.primary : '#FFFFFF'}
          style={styles.spinner}
        />
      ) : null}
      <Text style={getTextStyle()} allowFontScaling={true}>
        {title}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  spinner: {
    marginRight: 8,
  },
});
