import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_RESULTS = [
  { id: '1', subject: 'Mathematics', score: 92, grade: 'A' },
  { id: '2', subject: 'Science', score: 88, grade: 'B+' },
  { id: '3', subject: 'English', score: 95, grade: 'A+' },
  { id: '4', subject: 'History', score: 78, grade: 'C+' },
];

export default function ResultsScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.header, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.headerTitle, { color: tokens.colors.textPrimary }]}>Term 1 Examination</Text>
        <Text style={[styles.gpa, { color: tokens.colors.primary }]}>GPA: 3.8</Text>
      </View>

      <FlatList
        data={MOCK_RESULTS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.iconContainer}>
              <MaterialCommunityIcons name="book-open-page-variant" size={24} color={tokens.colors.primary} />
            </View>
            <View style={styles.subjectContainer}>
              <Text style={[styles.subject, { color: tokens.colors.textPrimary }]}>{item.subject}</Text>
            </View>
            <View style={styles.scoreContainer}>
              <Text style={[styles.score, { color: tokens.colors.textSecondary }]}>{item.score}%</Text>
              <Text style={[styles.grade, { color: tokens.colors.primary }]}>{item.grade}</Text>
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
  header: {
    padding: 20,
    margin: 16,
    borderRadius: 16,
    borderWidth: 1,
    alignItems: 'center',
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  gpa: {
    fontSize: 24,
    fontWeight: 'bold',
  },
  list: {
    padding: 16,
    paddingTop: 0,
  },
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
  },
  iconContainer: {
    marginRight: 16,
  },
  subjectContainer: {
    flex: 1,
  },
  subject: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  scoreContainer: {
    alignItems: 'flex-end',
  },
  score: {
    fontSize: 14,
    marginBottom: 4,
  },
  grade: {
    fontSize: 18,
    fontWeight: 'bold',
  },
});
