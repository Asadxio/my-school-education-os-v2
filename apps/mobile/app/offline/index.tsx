import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Switch } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function OfflineSyncScreen() {
  const { tokens } = useMobileTenant();
  const [syncEnabled, setSyncEnabled] = useState(true);

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <View style={styles.header}>
          <MaterialCommunityIcons name="wifi-off" size={32} color={tokens.colors.primary} />
          <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Offline Mode</Text>
        </View>
        <Text style={[styles.description, { color: tokens.colors.textSecondary }]}>
          You can access your data even without an internet connection. Changes will be synced automatically when you're back online.
        </Text>
        
        <View style={styles.settingRow}>
          <Text style={[styles.settingLabel, { color: tokens.colors.textPrimary }]}>Auto-sync when online</Text>
          <Switch
            value={syncEnabled}
            onValueChange={setSyncEnabled}
            trackColor={{ false: '#767577', true: tokens.colors.primary }}
          />
        </View>
      </View>

      <View style={[styles.statsCard, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.statsTitle, { color: tokens.colors.textPrimary }]}>Pending Sync</Text>
        <View style={styles.statItem}>
          <Text style={[styles.statValue, { color: tokens.colors.primary }]}>0</Text>
          <Text style={[styles.statLabel, { color: tokens.colors.textSecondary }]}>Items to upload</Text>
        </View>
        <TouchableOpacity style={[styles.syncButton, { backgroundColor: tokens.colors.primary }]}>
          <MaterialCommunityIcons name="sync" size={20} color="#fff" />
          <Text style={styles.syncButtonText}>Sync Now</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
  },
  card: {
    padding: 24,
    borderRadius: 16,
    borderWidth: 1,
    marginBottom: 16,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    marginLeft: 12,
  },
  description: {
    fontSize: 14,
    lineHeight: 20,
    marginBottom: 24,
  },
  settingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  settingLabel: {
    fontSize: 16,
    fontWeight: '500',
  },
  statsCard: {
    padding: 24,
    borderRadius: 16,
    borderWidth: 1,
    alignItems: 'center',
  },
  statsTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 16,
  },
  statItem: {
    alignItems: 'center',
    marginBottom: 24,
  },
  statValue: {
    fontSize: 36,
    fontWeight: 'bold',
  },
  statLabel: {
    fontSize: 14,
  },
  syncButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 24,
    width: '100%',
    justifyContent: 'center',
  },
  syncButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
    marginLeft: 8,
  },
});
