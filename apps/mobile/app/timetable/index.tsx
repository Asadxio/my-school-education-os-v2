import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, RefreshControl, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function TimetableScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [slots, setSlots] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await mobileEnterpriseFetch<any>('/api/v1/timetable/slots');
      if (res.success && res.data) {
        setSlots(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load timetable schedule');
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
        data={slots}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.subject, { color: tokens.colors.textPrimary }]}>{item.subject_name || item.name}</Text>
              <Text style={[styles.time, { color: tokens.colors.primary }]}>{item.start_time} - {item.end_time}</Text>
            </View>
            <View style={styles.footer}>
              <MaterialCommunityIcons name="account" size={14} color={tokens.colors.textSecondary} />
              <Text style={[styles.text, { color: tokens.colors.textSecondary }]}> Teacher: {item.teacher_name || 'Faculty'}</Text>
              <View style={styles.spacer} />
              <MaterialCommunityIcons name="door" size={14} color={tokens.colors.textSecondary} />
              <Text style={[styles.text, { color: tokens.colors.textSecondary }]}> Room: {item.room_name || 'Main Class'}</Text>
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
  list: { padding: 16 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
  subject: { fontSize: 16, fontWeight: 'bold' },
  time: { fontSize: 14, fontWeight: 'bold' },
  footer: { flexDirection: 'row', alignItems: 'center' },
  text: { fontSize: 12 },
  spacer: { width: 16 },
});
