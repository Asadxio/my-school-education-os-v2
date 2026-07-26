import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_ANNOUNCEMENTS = [
  { id: '1', title: 'Parent-Teacher Meeting', date: '2026-07-28', content: 'PTM for class 10A will be held in Hall A from 10 AM.' },
  { id: '2', title: 'Science Exhibition', date: '2026-08-02', content: 'Students can register project groups with their respective physics teachers.' },
];

export default function AnnouncementsScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_ANNOUNCEMENTS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.header}>
              <MaterialCommunityIcons name="bullhorn" size={24} color={tokens.colors.primary} />
              <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
            </View>
            <Text style={[styles.date, { color: tokens.colors.textSecondary }]}>Published: {item.date}</Text>
            <Text style={[styles.content, { color: tokens.colors.textPrimary }]}>{item.content}</Text>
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
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  title: {
    fontSize: 18,
    fontWeight: 'bold',
    marginLeft: 12,
    flex: 1,
  },
  date: {
    fontSize: 12,
    marginBottom: 8,
  },
  content: {
    fontSize: 14,
    lineHeight: 20,
  },
});
