import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, ActivityIndicator, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { offlineManager, QueuedRequest } from '../../src/lib/offline-manager';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function OfflineScreen() {
  const { tokens } = useMobileTenant();
  const [queue, setQueue] = useState<QueuedRequest[]>([]);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    setQueue(offlineManager.getQueue());
  }, []);

  const triggerSync = async () => {
    if (queue.length === 0) {
      Alert.alert('Queue Empty', 'No offline requests to sync.');
      return;
    }

    setSyncing(true);
    try {
      const result = await offlineManager.syncPendingQueue();
      Alert.alert('Sync Complete', `Successfully processed ${result} pending updates.`);
      setQueue(offlineManager.getQueue());
    } catch (e) {
      Alert.alert('Sync Error', 'Failed to synchronize all updates.');
    } finally {
      setSyncing(false);
    }
  };

  const handleClear = () => {
    offlineManager.clearQueue();
    setQueue([]);
    Alert.alert('Queue Cleared', 'All offline request logs purged.');
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={[styles.summary, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
        <Text style={[styles.summaryTitle, { color: tokens.colors.textPrimary }]}>Offline Queue</Text>
        <Text style={[styles.summaryDesc, { color: tokens.colors.textSecondary }]}>
          {queue.length} updates recorded locally while offline.
        </Text>
        <View style={styles.actionRow}>
          <TouchableOpacity 
            style={[styles.syncBtn, { backgroundColor: tokens.colors.primary }]}
            onPress={triggerSync}
            disabled={syncing}
          >
            {syncing ? (
              <ActivityIndicator color="#fff" size="small" />
            ) : (
              <>
                <MaterialCommunityIcons name="sync" size={18} color="#fff" />
                <Text style={styles.btnText}> Sync Now</Text>
              </>
            )}
          </TouchableOpacity>
          <TouchableOpacity style={[styles.clearBtn, { borderColor: tokens.colors.error }]} onPress={handleClear}>
            <Text style={{ color: tokens.colors.error, fontWeight: 'bold' }}>Clear Logs</Text>
          </TouchableOpacity>
        </View>
      </View>

      <FlatList
        data={queue}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.method, { color: tokens.colors.primary }]}>{item.method.toUpperCase()}</Text>
              <Text style={[styles.date, { color: tokens.colors.textSecondary }]}>
                {new Date(item.timestamp).toLocaleTimeString()}
              </Text>
            </View>
            <Text style={[styles.url, { color: tokens.colors.textPrimary }]} numberOfLines={1}>{item.url}</Text>
            {!!item.payload && (
              <Text style={[styles.payload, { color: tokens.colors.textSecondary }]} numberOfLines={2}>
                Payload: {JSON.stringify(item.payload)}
              </Text>
            )}
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  summary: { padding: 20, margin: 16, borderRadius: 16, borderWidth: 1, alignItems: 'center' },
  summaryTitle: { fontSize: 20, fontWeight: 'bold', marginBottom: 4 },
  summaryDesc: { fontSize: 14, marginBottom: 16, textAlign: 'center' },
  actionRow: { flexDirection: 'row', gap: 12 },
  syncBtn: { flexDirection: 'row', paddingHorizontal: 20, paddingVertical: 10, borderRadius: 20, alignItems: 'center' },
  clearBtn: { borderWidth: 1, paddingHorizontal: 20, paddingVertical: 10, borderRadius: 20, alignItems: 'center' },
  btnText: { color: '#fff', fontWeight: 'bold' },
  list: { padding: 16, paddingTop: 0 },
  card: { padding: 14, borderRadius: 12, marginBottom: 10, borderWidth: 1 },
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 8 },
  method: { fontWeight: 'bold', fontSize: 13 },
  url: { fontSize: 14, fontWeight: '500', marginBottom: 4 },
  payload: { fontSize: 12, fontFamily: 'monospace' },
  date: { fontSize: 12 },
});
