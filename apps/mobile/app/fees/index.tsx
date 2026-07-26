import React from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

const MOCK_FEES = [
  { id: '1', title: 'Term 1 Tuition', amount: '$500', dueDate: 'Past Due', status: 'Paid' },
  { id: '2', title: 'Term 2 Tuition', amount: '$500', dueDate: 'Aug 01, 2026', status: 'Pending' },
  { id: '3', title: 'Library Fee', amount: '$50', dueDate: 'Aug 15, 2026', status: 'Pending' },
];

export default function FeesScreen() {
  const { tokens } = useMobileTenant();

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.summary, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.summaryLabel, { color: tokens.colors.textSecondary }]}>Total Outstanding</Text>
        <Text style={[styles.summaryAmount, { color: tokens.colors.error }]}>$550.00</Text>
        <TouchableOpacity style={[styles.payButton, { backgroundColor: tokens.colors.primary }]}>
          <Text style={styles.payButtonText}>Pay Now</Text>
        </TouchableOpacity>
      </View>

      <FlatList
        data={MOCK_FEES}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardContent}>
              <View>
                <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
                <Text style={[styles.date, { color: tokens.colors.textSecondary }]}>Due: {item.dueDate}</Text>
              </View>
              <View style={styles.rightContent}>
                <Text style={[styles.amount, { color: tokens.colors.textPrimary }]}>{item.amount}</Text>
                <View style={[
                  styles.statusBadge, 
                  { backgroundColor: item.status === 'Paid' ? tokens.colors.success + '20' : tokens.colors.warning + '20' }
                ]}>
                  <Text style={[
                    styles.statusText, 
                    { color: item.status === 'Paid' ? tokens.colors.success : tokens.colors.warning }
                  ]}>{item.status}</Text>
                </View>
              </View>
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
  summary: {
    padding: 24,
    margin: 16,
    borderRadius: 16,
    borderWidth: 1,
    alignItems: 'center',
  },
  summaryLabel: {
    fontSize: 16,
    marginBottom: 8,
  },
  summaryAmount: {
    fontSize: 36,
    fontWeight: 'bold',
    marginBottom: 16,
  },
  payButton: {
    paddingHorizontal: 32,
    paddingVertical: 12,
    borderRadius: 24,
  },
  payButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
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
  cardContent: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  title: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  date: {
    fontSize: 14,
  },
  rightContent: {
    alignItems: 'flex-end',
  },
  amount: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 8,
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
});
