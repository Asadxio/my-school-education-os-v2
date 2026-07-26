import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_CLASSES = [
  { id: '1', name: 'Class 10A', students: 32, subject: 'Mathematics', room: 'Room 204' },
  { id: '2', name: 'Class 9B', students: 28, subject: 'Algebra basics', room: 'Room 102' },
];

export default function ClassesScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_CLASSES}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.header}>
              <MaterialCommunityIcons name="google-classroom" size={24} color={tokens.colors.primary} />
              <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.name}</Text>
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Subject: {item.subject}</Text>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Students enrolled: {item.students} | Room: {item.room}</Text>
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
  detail: {
    fontSize: 14,
    marginTop: 4,
  },
});
