import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Alert, RefreshControl } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';

export default function FeesScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await mobileEnterpriseFetch<any>('/finance/v2/ar/invoices');
      if (res.success && res.data) {
        setInvoices(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load fee invoices');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handlePay = async (invoiceId: string, amount: number) => {
    Alert.alert(
      'Online Payment',
      `Complete standard payment gateway verification for $${amount}?`,
      [
        { text: 'Cancel', style: 'cancel' },
        { 
          text: 'Pay Now', 
          onPress: async () => {
            setLoading(true);
            try {
              const res = await mobileEnterpriseFetch(`/finance/v2/ar/invoices/${invoiceId}/pay`, {
                method: 'PATCH',
                body: JSON.stringify({ amount_paid: amount })
              });
              if (res.success) {
                Alert.alert('Payment Successful', 'Receipt generated and synced.');
                loadData();
              } else {
                Alert.alert('Verification', 'Please check payment credentials and try again.');
              }
            } catch (e) {
              Alert.alert('Error', 'Failed to record online payment');
            } finally {
              setLoading(false);
            }
          }
        }
      ]
    );
  };

  const totalOutstanding = invoices
    .filter(i => i.status !== 'PAID')
    .reduce((acc, curr) => acc + (curr.amount || 0), 0);

  if (loading && !refreshing) {
    return (
      <View style={[styles.center, { backgroundColor: tokens.colors.background }]}>
        <Spinner size="large" />
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.summary, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.summaryLabel, { color: tokens.colors.textSecondary }]}>Total Outstanding Balance</Text>
        <Text style={[styles.summaryAmount, { color: tokens.colors.error }]}>${totalOutstanding.toFixed(2)}</Text>
      </View>

      <FlatList
        data={invoices}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardContent}>
              <View style={{ flex: 1 }}>
                <Text style={[styles.title, { color: tokens.colors.textPrimary }]} numberOfLines={1}>{item.title || item.invoice_number}</Text>
                <Text style={[styles.date, { color: tokens.colors.textSecondary }]}>Due: {item.due_date || 'N/A'}</Text>
              </View>
              <View style={styles.rightContent}>
                <Text style={[styles.amount, { color: tokens.colors.textPrimary }]}>${item.amount || 0}</Text>
                {item.status === 'PAID' ? (
                  <View style={[styles.badge, { backgroundColor: tokens.colors.success + '20' }]}>
                    <Text style={{ color: tokens.colors.success, fontSize: 11, fontWeight: 'bold' }}>PAID</Text>
                  </View>
                ) : (
                  <TouchableOpacity 
                    style={[styles.payBtn, { backgroundColor: tokens.colors.primary }]}
                    onPress={() => handlePay(item.id, item.amount)}
                  >
                    <Text style={styles.payBtnText}>PAY</Text>
                  </TouchableOpacity>
                )}
              </View>
            </View>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  summary: { padding: 20, margin: 16, borderRadius: 16, borderWidth: 1, alignItems: 'center' },
  summaryLabel: { fontSize: 14, marginBottom: 4 },
  summaryAmount: { fontSize: 32, fontWeight: 'bold' },
  list: { padding: 16, paddingTop: 0 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  cardContent: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  title: { fontSize: 16, fontWeight: 'bold', marginBottom: 4 },
  date: { fontSize: 12 },
  rightContent: { alignItems: 'flex-end', gap: 6 },
  amount: { fontSize: 16, fontWeight: 'bold' },
  payBtn: { paddingHorizontal: 16, paddingVertical: 6, borderRadius: 16 },
  payBtnText: { color: '#fff', fontSize: 12, fontWeight: 'bold' },
  badge: { paddingHorizontal: 12, paddingVertical: 4, borderRadius: 12 },
});
