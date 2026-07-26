import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_ATTENDANCE = [
  { id: '1', date: '2026-07-18', status: 'Present', type: 'Regular' },
  { id: '2', date: '2026-07-17', status: 'Present', type: 'Regular' },
  { id: '3', date: '2026-07-16', status: 'Absent', type: 'Sick Leave' },
  { id: '4', date: '2026-07-15', status: 'Present', type: 'Regular' },
];

export default function AttendanceScreen() {
  const { tokens } = useMobileTenant();

  const getStatusColor = (status: string) => {
    return status === 'Present' ? tokens.colors.success : tokens.colors.error;
  };

  const getStatusIcon = (status: string) => {
    return status === 'Present' ? 'check-circle' : 'close-circle';
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.summary, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <View style={styles.summaryItem}>
          <Text style={[styles.summaryValue, { color: tokens.colors.primary }]}>85%</Text>
          <Text style={[styles.summaryLabel, { color: tokens.colors.textSecondary }]}>Overall</Text>
        </View>
        <View style={styles.divider} />
        <View style={styles.summaryItem}>
          <Text style={[styles.summaryValue, { color: tokens.colors.success }]}>15</Text>
          <Text style={[styles.summaryLabel, { color: tokens.colors.textSecondary }]}>Present</Text>
        </View>
        <View style={styles.divider} />
        <View style={styles.summaryItem}>
          <Text style={[styles.summaryValue, { color: tokens.colors.error }]}>3</Text>
          <Text style={[styles.summaryLabel, { color: tokens.colors.textSecondary }]}>Absent</Text>
        </View>
      </View>

      <FlatList
        data={MOCK_ATTENDANCE}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.date, { color: tokens.colors.textPrimary }]}>{item.date}</Text>
              <View style={styles.statusContainer}>
                <MaterialCommunityIcons name={getStatusIcon(item.status)} size={20} color={getStatusColor(item.status)} />
                <Text style={[styles.status, { color: getStatusColor(item.status) }]}>{item.status}</Text>
              </View>
            </View>
            <Text style={[styles.type, { color: tokens.colors.textSecondary }]}>{item.type}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  summary: {
    flexDirection: 'row',
    padding: 20,
    margin: 16,
    borderRadius: 16,
    borderWidth: 1,
    justifyContent: 'space-around',
    alignItems: 'center',
  },
  summaryItem: {
    alignItems: 'center',
  },
  summaryValue: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  summaryLabel: {
    fontSize: 14,
  },
  divider: {
    width: 1,
    height: 40,
    backgroundColor: '#E0E0E0',
  },
  list: {
    padding: 16,
    paddingTop: 0,
  },
  card: {
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  date: {
    fontSize: 16,
    fontWeight: '600',
  },
  statusContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  status: {
    fontSize: 14,
    fontWeight: 'bold',
    marginLeft: 4,
  },
  type: {
    fontSize: 14,
  },
});
