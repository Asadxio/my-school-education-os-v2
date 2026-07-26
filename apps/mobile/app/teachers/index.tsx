import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

const MOCK_TEACHERS = [
  { id: '1', name: 'Mr. John Smith', subject: 'Mathematics', class: 'Class 10A', status: 'Present' },
  { id: '2', name: 'Mrs. Emily Davis', subject: 'English Literature', class: 'Class 9B', status: 'Present' },
  { id: '3', name: 'Dr. Robert Carter', subject: 'Physics', class: 'Class 12C', status: 'Absent' },
];

export default function TeachersScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_TEACHERS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.name}</Text>
              <View style={[
                styles.badge, 
                { backgroundColor: item.status === 'Present' ? tokens.colors.success + '20' : tokens.colors.error + '20' }
              ]}>
                <Text style={[
                  styles.badgeText, 
                  { color: item.status === 'Present' ? tokens.colors.success : tokens.colors.error }
                ]}>
                  {item.status}
                </Text>
              </View>
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Subject: {item.subject}</Text>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Assigned: {item.class}</Text>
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
  list: {
    padding: 16,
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
  name: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  badgeText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  detail: {
    fontSize: 14,
    marginTop: 4,
  },
});
