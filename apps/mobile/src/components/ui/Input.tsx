import React from 'react';
import {
  View,
  TextInput,
  Text,
  StyleSheet,
  TextInputProps,
} from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileInputProps extends TextInputProps {
  label: string;
  error?: string;
  helperText?: string;
  testID?: string;
}

export function Input({
  label,
  error,
  helperText,
  testID,
  ...rest
}: MobileInputProps) {
  const { tokens } = useMobileTenant();

  return (
    <View style={styles.container}>
      <Text
        style={[styles.label, { color: tokens.colors.textPrimary }]}
        allowFontScaling={true}
      >
        {label}
      </Text>
      <TextInput
        style={[
          styles.input,
          {
            backgroundColor: tokens.colors.surface,
            borderColor: error ? tokens.colors.error : tokens.colors.border,
            color: tokens.colors.textPrimary,
          },
        ]}
        placeholderTextColor={tokens.colors.textSecondary}
        allowFontScaling={true}
        accessible={true}
        accessibilityLabel={label}
        accessibilityHint={helperText}
        testID={testID}
        {...rest}
      />
      {error ? (
        <Text
          style={[styles.errorText, { color: tokens.colors.error }]}
          accessible={true}
          accessibilityRole="alert"
          allowFontScaling={true}
        >
          {error}
        </Text>
      ) : helperText ? (
        <Text
          style={[styles.helperText, { color: tokens.colors.textSecondary }]}
          allowFontScaling={true}
        >
          {helperText}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginBottom: 16,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    marginBottom: 6,
  },
  input: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 15,
  },
  errorText: {
    fontSize: 12,
    marginTop: 4,
    fontWeight: '500',
  },
  helperText: {
    fontSize: 12,
    marginTop: 4,
  },
});
