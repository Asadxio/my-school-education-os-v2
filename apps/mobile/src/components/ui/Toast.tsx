import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileToastProps {
  message: string;
  type?: 'success' | 'error' | 'info';
  onDismiss?: () => void;
  testID?: string;
}

export function Toast({
  message,
  type = 'info',
  onDismiss,
  testID,
}: MobileToastProps) {
  const { tokens } = useMobileTenant();

  const getBgColor = () => {
    switch (type) {
      case 'success':
        return tokens.colors.success;
      case 'error':
        return tokens.colors.error;
      case 'info':
      default:
        return tokens.colors.primary;
    }
  };

  return (
    <View
      style={[styles.container, { backgroundColor: getBgColor() }]}
      accessible={true}
      accessibilityRole="alert"
      accessibilityLiveRegion="assertive"
      testID={testID}
    >
      <Text style={styles.message} allowFontScaling={true}>
        {message}
      </Text>
      {onDismiss ? (
        <TouchableOpacity
          onPress={onDismiss}
          accessible={true}
          accessibilityRole="button"
          accessibilityLabel="Dismiss Toast"
        >
          <Text style={styles.dismissText}>✕</Text>
        </TouchableOpacity>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 8,
    marginVertical: 6,
  },
  message: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '600',
    flex: 1,
  },
  dismissText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '700',
    marginLeft: 12,
  },
});
