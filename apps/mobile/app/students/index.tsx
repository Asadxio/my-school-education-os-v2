import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, RefreshControl, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';

export default function StudentsScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [students, setStudents] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async (q = '') => {
    setLoading(true);
    try {
      const url = q ? `/api/v1/students/search?q=${encodeURIComponent(q)}` : '/api/v1/students/search';
      const res = await mobileEnterpriseFetch<any>(url);
      if (res.success && res.data) {
        setStudents(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load student directory');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <TextInput
        style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
        placeholder="Search students directory..."
        placeholderTextColor={tokens.colors.textSecondary}
        value={search}
        onChangeText={(val) => { setSearch(val); loadData(val); }}
      />
      
      {loading && !refreshing ? (
        <View style={styles.center}><Spinner size="large" /></View>
      ) : (
        <FlatList
          data={students}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
          renderItem={({ item }) => (
            <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.first_name} {item.last_name}</Text>
              <Text style={{ color: tokens.colors.textSecondary, fontSize: 13 }}>Roll No: {item.roll_number || 'N/A'}</Text>
              <Text style={{ color: tokens.colors.textSecondary, fontSize: 13 }}>Program: {item.program || 'General'}</Text>
            </View>
          )}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center', marginTop: 32 },
  input: { margin: 16, borderWidth: 1, borderRadius: 8, padding: 12, fontSize: 16 },
  list: { padding: 16, paddingTop: 0 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  name: { fontSize: 16, fontWeight: 'bold', marginBottom: 4 },
});
