import React from 'react';
import { View, Text, StyleSheet, FlatList } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_SCHOOLS = [
  { id: '1', name: 'Enterprise Academy Global (Primary)', address: '123 Education St, NY', type: 'Primary School', branches: 'Branch A' },
  { id: '2', name: 'Enterprise Academy Global (Secondary)', address: '456 Academic Ave, NY', type: 'High School', branches: 'Branch B' },
];

export default function SchoolsScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_SCHOOLS}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <MaterialCommunityIcons name="school" size={24} color={tokens.colors.primary} />
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.name}</Text>
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Address: {item.address}</Text>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Type: {item.type} | Branch: {item.branches}</Text>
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
    alignItems: 'center',
    marginBottom: 8,
  },
  name: {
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
