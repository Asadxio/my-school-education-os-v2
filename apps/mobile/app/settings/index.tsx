import React, { useState } from 'react';
import { View, Text, StyleSheet, Switch, TouchableOpacity, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

export default function SettingsScreen() {
  const { tokens, themeMode, setThemeMode, locale, switchLocale } = useMobileTenant();
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);

  const toggleTheme = () => {
    const nextMode = themeMode === 'dark' ? 'light' : 'dark';
    setThemeMode(nextMode);
  };

  const toggleLanguage = () => {
    const nextLocale = locale === 'en' ? 'ar' : 'en';
    switchLocale(nextLocale);
    Alert.alert('Language Updated', `Active language set to ${nextLocale.toUpperCase()}`);
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.section, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.sectionTitle, { color: tokens.colors.textPrimary }]}>General Preferences</Text>
        
        <View style={styles.row}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Dark Mode</Text>
          <Switch
            value={themeMode === 'dark'}
            onValueChange={toggleTheme}
            trackColor={{ false: '#767577', true: tokens.colors.primary }}
          />
        </View>

        <View style={styles.separator} />

        <TouchableOpacity style={styles.row} onPress={toggleLanguage}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Language (English / Arabic)</Text>
          <Text style={[styles.value, { color: tokens.colors.primary }]}>{locale.toUpperCase()}</Text>
        </TouchableOpacity>

        <View style={styles.separator} />

        <View style={styles.row}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Push Notifications</Text>
          <Switch
            value={notificationsEnabled}
            onValueChange={setNotificationsEnabled}
            trackColor={{ false: '#767577', true: tokens.colors.primary }}
          />
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
  },
  section: {
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 16,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
  },
  label: {
    fontSize: 16,
  },
  value: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  separator: {
    height: 1,
    backgroundColor: '#E2E8F0',
    marginVertical: 4,
  },
});
