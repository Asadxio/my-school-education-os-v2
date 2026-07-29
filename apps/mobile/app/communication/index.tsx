import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, RefreshControl, Alert } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function CommunicationScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [userId, setUserId] = useState('');
  const [conversations, setConversations] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const storedRole = await AsyncStorage.getItem('userRole') || 'student';
      const uid = 'usr_' + storedRole;
      setUserId(uid);

      const res = await mobileEnterpriseFetch<any>(`/api/v1/communication/messages/conversations/${uid}`);
      if (res.success && res.data) {
        setConversations(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load conversations');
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
        data={conversations}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <TouchableOpacity style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.sender, { color: tokens.colors.textPrimary }]}>{item.recipient_name || 'School Contact'}</Text>
              <Text style={[styles.time, { color: tokens.colors.textSecondary }]}>{item.last_message_time || 'N/A'}</Text>
            </View>
            <Text style={[styles.snippet, { color: tokens.colors.textSecondary }]} numberOfLines={1}>
              {item.last_message_snippet || 'Click to view conversation thread'}
            </Text>
          </TouchableOpacity>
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
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  sender: { fontSize: 16, fontWeight: 'bold' },
  time: { fontSize: 12 },
  snippet: { fontSize: 14 },
});
