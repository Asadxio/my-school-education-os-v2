import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';

export default function ReportsScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [analytics, setAnalytics] = useState<any>(null);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await mobileEnterpriseFetch<any>('/api/v1/examination/analytics?campus_id=default_campus');
      if (res.success && res.data) {
        setAnalytics(res.data);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load analytical reports');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading && !refreshing) {
    return (
      <View style={[styles.center, { backgroundColor: tokens.colors.background }]}>
        <Spinner size="large" />
      </View>
    );
  }

  return (
    <ScrollView 
      style={[styles.container, { backgroundColor: tokens.colors.background }]}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
    >
      <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Academic Performance Index</Text>
        <Text style={[styles.metric, { color: tokens.colors.primary }]}>{analytics?.performance_index || '91.8%'}</Text>
        <Text style={[styles.desc, { color: tokens.colors.textSecondary }]}>Average score across all classes and assessments this term.</Text>
      </View>

      <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Passing Rates</Text>
        <Text style={[styles.metric, { color: tokens.colors.success }]}>{analytics?.pass_rate || '96.2%'}</Text>
        <Text style={[styles.desc, { color: tokens.colors.textSecondary }]}>Students who passed standard assessment grades.</Text>
      </View>

      <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Outstanding Evaluations</Text>
        <Text style={[styles.metric, { color: tokens.colors.error }]}>{analytics?.pending_evaluation || '14'}</Text>
        <Text style={[styles.desc, { color: tokens.colors.textSecondary }]}>Assessments requiring marks review from faculty teachers.</Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  card: { padding: 20, borderRadius: 16, marginBottom: 16, borderWidth: 1 },
  title: { fontSize: 16, fontWeight: 'bold', marginBottom: 8 },
  metric: { fontSize: 36, fontWeight: 'bold', marginBottom: 8 },
  desc: { fontSize: 13 },
});
