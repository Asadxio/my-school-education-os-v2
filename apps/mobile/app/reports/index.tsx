import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function ReportsScreen() {
  const { tokens } = useMobileTenant();

  const handleExport = (format: string) => {
    Alert.alert('Success', `Exporting Executive Summary report as ${format}...`);
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Executive Reporting Console</Text>
        <Text style={[styles.description, { color: tokens.colors.textSecondary }]}>
          Generate and export the latest attendance summaries, financial status, and enrollment figures.
        </Text>
        
        <View style={styles.buttonRow}>
          <TouchableOpacity style={[styles.button, { backgroundColor: tokens.colors.primary }]} onPress={() => handleExport('PDF')}>
            <MaterialCommunityIcons name="file-pdf-box" size={24} color="#fff" />
            <Text style={styles.buttonText}>Export PDF</Text>
          </TouchableOpacity>
          
          <TouchableOpacity style={[styles.button, { backgroundColor: tokens.colors.primary }]} onPress={() => handleExport('CSV')}>
            <MaterialCommunityIcons name="file-excel-box" size={24} color="#fff" />
            <Text style={styles.buttonText}>Export CSV</Text>
          </TouchableOpacity>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
    justifyContent: 'center',
  },
  card: {
    padding: 24,
    borderRadius: 16,
    borderWidth: 1,
    alignItems: 'center',
  },
  title: {
    fontSize: 22,
    fontWeight: 'bold',
    marginBottom: 12,
  },
  description: {
    fontSize: 14,
    textAlign: 'center',
    lineHeight: 20,
    marginBottom: 24,
  },
  buttonRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    width: '100%',
  },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 20,
    borderRadius: 8,
  },
  buttonText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: 'bold',
    marginLeft: 8,
  },
});
