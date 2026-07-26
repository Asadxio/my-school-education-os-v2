import React, { ReactNode } from 'react';
import {
  TouchableOpacity,
  View,
  Text,
  StyleSheet,
} from 'react-native';
import { useMobileTenant } from '../../context/MobileTenantContext';

export interface MobileListItemProps {
  title: string;
  subtitle?: string;
  leftElement?: ReactNode;
  rightElement?: ReactNode;
  onPress?: () => void;
  testID?: string;
}

export function ListItem({
  title,
  subtitle,
  leftElement,
  rightElement,
  onPress,
  testID,
}: MobileListItemProps) {
  const { tokens } = useMobileTenant();

  const content = (
    <>
      {leftElement ? <View style={styles.left}>{leftElement}</View> : null}
      <View style={styles.center}>
        <Text
          style={[styles.title, { color: tokens.colors.textPrimary }]}
          allowFontScaling={true}
        >
          {title}
        </Text>
        {subtitle ? (
          <Text
            style={[styles.subtitle, { color: tokens.colors.textSecondary }]}
            allowFontScaling={true}
          >
            {subtitle}
          </Text>
        ) : null}
      </View>
      {rightElement ? <View style={styles.right}>{rightElement}</View> : null}
    </>
  );

  const containerStyle = [
    styles.container,
    {
      backgroundColor: tokens.colors.surface,
      borderBottomColor: tokens.colors.border,
    },
  ];

  if (onPress) {
    return (
      <TouchableOpacity
        style={containerStyle}
        onPress={onPress}
        accessible={true}
        accessibilityRole="button"
        accessibilityLabel={title}
        accessibilityHint={subtitle}
        testID={testID}
      >
        {content}
      </TouchableOpacity>
    );
  }

  return (
    <View
      style={containerStyle}
      accessible={true}
      accessibilityRole="none"
      accessibilityLabel={title}
      testID={testID}
    >
      {content}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 14,
    paddingHorizontal: 16,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  left: {
    marginRight: 12,
  },
  center: {
    flex: 1,
  },
  title: {
    fontSize: 16,
    fontWeight: '600',
  },
  subtitle: {
    fontSize: 13,
    marginTop: 2,
  },
  right: {
    marginLeft: 12,
  },
});
