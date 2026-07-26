import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

const MOCK_BOOKS = [
  { id: '1', title: 'Introduction to Algorithms', author: 'Cormen, Leiserson, Rivest', status: 'Available', copies: 3 },
  { id: '2', title: 'A Brief History of Time', author: 'Stephen Hawking', status: 'Checked Out', copies: 0 },
  { id: '3', title: 'Calculus: Early Transcendentals', author: 'James Stewart', status: 'Available', copies: 1 },
];

export default function LibraryScreen() {
  const { tokens } = useMobileTenant();
  const [search, setSearch] = useState('');

  const filtered = MOCK_BOOKS.filter(b => 
    b.title.toLowerCase().includes(search.toLowerCase()) ||
    b.author.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.searchContainer}>
        <TextInput
          style={[styles.searchInput, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Search books by title or author..."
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
              <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
              <View style={[
                styles.badge, 
                { backgroundColor: item.status === 'Available' ? tokens.colors.success + '20' : tokens.colors.error + '20' }
              ]}>
                <Text style={[
                  styles.badgeText, 
                  { color: item.status === 'Available' ? tokens.colors.success : tokens.colors.error }
                ]}>
                  {item.status}
                </Text>
              </View>
            </View>
            <Text style={[styles.author, { color: tokens.colors.textSecondary }]}>By {item.author}</Text>
            <Text style={[styles.copies, { color: tokens.colors.textSecondary }]}>Copies Available: {item.copies}</Text>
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
  title: {
    fontSize: 16,
    fontWeight: 'bold',
    flex: 1,
    marginRight: 8,
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  badgeText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  author: {
    fontSize: 14,
    marginBottom: 4,
  },
  copies: {
    fontSize: 12,
  },
});
