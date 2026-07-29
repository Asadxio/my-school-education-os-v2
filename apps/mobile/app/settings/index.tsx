import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, Switch, TouchableOpacity, ScrollView, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function SettingsScreen() {
  const { tokens } = useMobileTenant();
  const [darkMode, setDarkMode] = useState(true);
  const [biometrics, setBiometrics] = useState(false);
  const [rtl, setRtl] = useState(false);
  const [notifications, setNotifications] = useState(true);

  useEffect(() => {
    const loadSettings = async () => {
      try {
        const storedBio = await AsyncStorage.getItem('biometricsEnabled');
        setBiometrics(storedBio === 'true');
        const storedRtl = await AsyncStorage.getItem('rtlEnabled');
        setRtl(storedRtl === 'true');
      } catch (e) {}
    };
    loadSettings();
  }, []);

  const toggleBiometrics = async (val: boolean) => {
    setBiometrics(val);
    await AsyncStorage.setItem('biometricsEnabled', val ? 'true' : 'false');
  };

  const toggleRtl = async (val: boolean) => {
    setRtl(val);
    await AsyncStorage.setItem('rtlEnabled', val ? 'true' : 'false');
    Alert.alert('RTL Mode', 'Restart application to apply RTL layout structures.');
  };

  return (
    <ScrollView style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.section}>
        <Text style={[styles.sectionTitle, { color: tokens.colors.primary }]}>Preferences</Text>
        
        <View style={[styles.row, { borderColor: tokens.colors.border }]}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Dark Mode</Text>
          <Switch value={darkMode} onValueChange={setDarkMode} trackColor={{ true: tokens.colors.primary }} />
        </View>

        <View style={[styles.row, { borderColor: tokens.colors.border }]}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Biometric Authentication</Text>
          <Switch value={biometrics} onValueChange={toggleBiometrics} trackColor={{ true: tokens.colors.primary }} />
        </View>

        <View style={[styles.row, { borderColor: tokens.colors.border }]}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>RTL Layout</Text>
          <Switch value={rtl} onValueChange={toggleRtl} trackColor={{ true: tokens.colors.primary }} />
        </View>
        
        <View style={[styles.row, { borderColor: tokens.colors.border }]}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Push Notifications</Text>
          <Switch value={notifications} onValueChange={setNotifications} trackColor={{ true: tokens.colors.primary }} />
        </View>
      </View>

      <View style={styles.section}>
        <Text style={[styles.sectionTitle, { color: tokens.colors.primary }]}>Information</Text>
        
        <View style={[styles.row, { borderColor: tokens.colors.border }]}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>App Version</Text>
          <Text style={{ color: tokens.colors.textSecondary }}>1.0.0 (Build 42)</Text>
        </View>
        
        <View style={[styles.row, { borderColor: tokens.colors.border }]}>
          <Text style={[styles.label, { color: tokens.colors.textPrimary }]}>Ecosystem Tenant</Text>
          <Text style={{ color: tokens.colors.textSecondary }}>Default Campus</Text>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  section: { padding: 16 },
  sectionTitle: { fontSize: 16, fontWeight: 'bold', marginBottom: 12, textTransform: 'uppercase' },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 16, borderBottomWidth: 1 },
  label: { fontSize: 16, fontWeight: '500' },
});
