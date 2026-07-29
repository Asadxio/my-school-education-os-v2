import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, RefreshControl, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function AnnouncementsScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [announcements, setAnnouncements] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await mobileEnterpriseFetch<any>('/api/v1/communication/announcements?campus_id=default_campus');
      if (res.success && res.data) {
        setAnnouncements(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load school announcements');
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
        data={announcements}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
              <View style={[styles.badge, { backgroundColor: tokens.colors.primary + '20' }]}>
                <Text style={{ color: tokens.colors.primary, fontSize: 10, fontWeight: 'bold' }}>{item.target_type || 'ALL'}</Text>
              </View>
            </View>
            <Text style={[styles.content, { color: tokens.colors.textSecondary }]}>{item.content || item.description}</Text>
            <Text style={[styles.date, { color: tokens.colors.textSecondary }]}>Published: {item.published_at || item.created_at || 'N/A'}</Text>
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
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
  title: { fontSize: 16, fontWeight: 'bold', flex: 1, marginRight: 8 },
  badge: { paddingHorizontal: 8, paddingVertical: 4, borderRadius: 6 },
  content: { fontSize: 14, marginBottom: 12 },
  date: { fontSize: 11, textAlign: 'right' },
});
