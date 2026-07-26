import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_EXAMS = [
  { id: '1', title: 'Mathematics Midterm', date: '2026-08-10', duration: '2 Hours', syllabus: 'Algebra & Geometry' },
  { id: '2', title: 'Physics Final Exam', date: '2026-08-14', duration: '3 Hours', syllabus: 'Mechanics & Thermodynamics' },
];

export default function ExamsScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_EXAMS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.header}>
              <MaterialCommunityIcons name="file-document-edit" size={24} color={tokens.colors.primary} />
              <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Date: {item.date} | Duration: {item.duration}</Text>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Syllabus: {item.syllabus}</Text>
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
