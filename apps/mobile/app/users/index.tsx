import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

const MOCK_USERS = [
  { id: '1', name: 'Alice Smith', email: 'alice@myschool.com', role: 'Teacher', status: 'Active' },
  { id: '2', name: 'Bob Johnson', email: 'bob@myschool.com', role: 'Student', status: 'Active' },
  { id: '3', name: 'Charlie Brown', email: 'charlie@myschool.com', role: 'Parent', status: 'Inactive' },
  { id: '4', name: 'Diana Prince', email: 'diana@myschool.com', role: 'Admin', status: 'Active' },
];

export default function UsersScreen() {
  const { tokens } = useMobileTenant();
  const [search, setSearch] = useState('');

  const filteredUsers = MOCK_USERS.filter(u => 
    u.name.toLowerCase().includes(search.toLowerCase()) || 
    u.role.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.searchBarContainer}>
        <TextInput
          style={[styles.searchInput, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Search users by name or role..."
          placeholderTextColor={tokens.colors.textSecondary}
          value={search}
          onChangeText={setSearch}
          accessibilityLabel="Search users search bar"
        />
      </View>

      <FlatList
        data={filteredUsers}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.name}</Text>
              <View style={[
                styles.statusBadge, 
                { backgroundColor: item.status === 'Active' ? tokens.colors.success + '20' : tokens.colors.error + '20' }
              ]}>
                <Text style={[
                  styles.statusText, 
                  { color: item.status === 'Active' ? tokens.colors.success : tokens.colors.error }
                ]}>
                  {item.status}
                </Text>
              </View>
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>{item.email} • {item.role}</Text>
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
  searchBarContainer: {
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
  statusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  statusText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  detail: {
    fontSize: 14,
  },
});
