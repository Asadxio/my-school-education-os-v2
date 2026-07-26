import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

const MOCK_STUDENTS = [
  { id: '1', name: 'John Doe', rollNo: '101', class: 'Class 10A', attendance: '92%' },
  { id: '2', name: 'Jane Miller', rollNo: '102', class: 'Class 10A', attendance: '95%' },
  { id: '3', name: 'Sam Wilson', rollNo: '103', class: 'Class 9B', attendance: '88%' },
];

export default function StudentsScreen() {
  const { tokens } = useMobileTenant();
  const [search, setSearch] = useState('');

  const filtered = MOCK_STUDENTS.filter(s => 
    s.name.toLowerCase().includes(search.toLowerCase()) || 
    s.class.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.searchContainer}>
        <TextInput
          style={[styles.searchInput, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Search students..."
          placeholderTextColor={tokens.colors.textSecondary}
          value={search}
          onChangeText={setSearch}
        />
      </View>

      <FlatList
        data={filtered}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.name}</Text>
              <Text style={[styles.roll, { color: tokens.colors.primary }]}>Roll No: {item.rollNo}</Text>
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Class: {item.class} | Attendance: {item.attendance}</Text>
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
  searchContainer: {
    padding: 16,
  },
  searchInput: {
    borderWidth: 1,
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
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
    marginBottom: 6,
  },
  name: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  roll: {
    fontSize: 14,
    fontWeight: 'bold',
  },
  detail: {
    fontSize: 14,
  },
});
