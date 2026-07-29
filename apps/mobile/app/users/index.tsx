import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, RefreshControl, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';

export default function TeachersScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [teachers, setTeachers] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await mobileEnterpriseFetch<any>('/api/v1/hr/employees');
      if (res.success && res.data) {
        setTeachers(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load teacher HR logs');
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
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={teachers}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.first_name} {item.last_name}</Text>
            <Text style={{ color: tokens.colors.textSecondary, fontSize: 13 }}>Department: {item.department || 'Education'}</Text>
            <Text style={{ color: tokens.colors.textSecondary, fontSize: 13 }}>Email: {item.email || 'N/A'}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  list: { padding: 16 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  name: { fontSize: 16, fontWeight: 'bold', marginBottom: 4 },
});
