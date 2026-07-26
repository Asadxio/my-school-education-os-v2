import React from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_HOMEWORK = [
  { id: '1', subject: 'Mathematics', title: 'Algebra Equations', dueDate: 'Tomorrow', status: 'Pending' },
  { id: '2', subject: 'Science', title: 'Physics Lab Report', dueDate: 'Jul 20, 2026', status: 'Completed' },
  { id: '3', subject: 'English', title: 'Essay on Shakespeare', dueDate: 'Jul 22, 2026', status: 'Pending' },
];

export default function HomeworkScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_HOMEWORK}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <TouchableOpacity style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <View style={[styles.badge, { backgroundColor: tokens.colors.primary + '20' }]}>
                <Text style={[styles.badgeText, { color: tokens.colors.primary }]}>{item.subject}</Text>
              </View>
              <View style={[
                styles.statusBadge, 
                { backgroundColor: item.status === 'Completed' ? tokens.colors.success + '20' : tokens.colors.warning + '20' }
              ]}>
                <Text style={[
                  styles.statusText, 
                  { color: item.status === 'Completed' ? tokens.colors.success : tokens.colors.warning }
                ]}>{item.status}</Text>
              </View>
            </View>
            <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
            <View style={styles.footer}>
              <MaterialCommunityIcons name="calendar-clock" size={16} color={tokens.colors.textSecondary} />
              <Text style={[styles.date, { color: tokens.colors.textSecondary }]}> Due: {item.dueDate}</Text>
            </View>
          </TouchableOpacity>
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
    marginBottom: 12,
  },
  badge: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 16,
  },
  badgeText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  statusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
  },
  statusText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  title: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 12,
  },
  footer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  date: {
    fontSize: 14,
  },
});
