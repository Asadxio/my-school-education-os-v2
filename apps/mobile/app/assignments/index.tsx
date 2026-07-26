import React from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_ASSIGNMENTS = [
  { id: '1', subject: 'History', title: 'World War II Project', score: '85/100', status: 'Graded' },
  { id: '2', subject: 'Computer Science', title: 'Python Basics', score: null, status: 'Submitted' },
];

export default function AssignmentsScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_ASSIGNMENTS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <TouchableOpacity style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.subject, { color: tokens.colors.primary }]}>{item.subject}</Text>
              <View style={[
                styles.statusBadge, 
                { backgroundColor: item.status === 'Graded' ? tokens.colors.success + '20' : tokens.colors.primary + '20' }
              ]}>
                <Text style={[
                  styles.statusText, 
                  { color: item.status === 'Graded' ? tokens.colors.success : tokens.colors.primary }
                ]}>{item.status}</Text>
              </View>
            </View>
            <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
            {item.score && (
              <View style={styles.scoreContainer}>
                <MaterialCommunityIcons name="star-circle" size={20} color={tokens.colors.warning} />
                <Text style={[styles.score, { color: tokens.colors.textPrimary }]}> Score: {item.score}</Text>
              </View>
            )}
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
    marginBottom: 8,
  },
  subject: {
    fontSize: 14,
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
  scoreContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  score: {
    fontSize: 14,
    fontWeight: '600',
  },
});
