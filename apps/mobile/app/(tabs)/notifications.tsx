import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_NOTIFICATIONS = [
  { id: '1', title: 'New Assignment', message: 'Math assignment is due tomorrow', time: '2 hours ago', icon: 'book' },
  { id: '2', title: 'Fee Reminder', message: 'Term 2 fees are due next week', time: '1 day ago', icon: 'cash' },
  { id: '3', title: 'Attendance Alert', message: 'You were marked absent yesterday', time: '2 days ago', icon: 'calendar-alert' },
];

export default function NotificationsScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_NOTIFICATIONS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.notificationCard, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={[styles.iconContainer, { backgroundColor: tokens.colors.primary + '20' }]}>
              <MaterialCommunityIcons name={item.icon as any} size={24} color={tokens.colors.primary} />
            </View>
            <View style={styles.textContainer}>
              <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
              <Text style={[styles.message, { color: tokens.colors.textSecondary }]}>{item.message}</Text>
              <Text style={[styles.time, { color: tokens.colors.primary }]}>{item.time}</Text>
            </View>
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
  notificationCard: {
    flexDirection: 'row',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
  },
  iconContainer: {
    width: 48,
    height: 48,
    borderRadius: 24,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 16,
  },
  textContainer: {
    flex: 1,
  },
  title: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  message: {
    fontSize: 14,
    marginBottom: 8,
  },
  time: {
    fontSize: 12,
    fontWeight: '600',
  },
});
