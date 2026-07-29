import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, RefreshControl, Alert } from 'react-native';
import * as FileSystem from 'expo-file-system';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function ResultsScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [results, setResults] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await mobileEnterpriseFetch<any>('/api/v1/examination/results');
      if (res.success && res.data) {
        setResults(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load exam results');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const downloadReportCard = async (resultId: string) => {
    setLoading(true);
    try {
      // Simulate file download by writing a local PDF mock
      const fileUri = `${FileSystem.documentDirectory}report_card_${resultId}.pdf`;
      await FileSystem.writeAsStringAsync(fileUri, 'PDF Document Binary Payload Mock content', {
        encoding: FileSystem.EncodingType.UTF8
      });
      
      Alert.alert('Download Complete', `File saved securely at:\n${fileUri}`);
    } catch (e) {
      Alert.alert('Error', 'Failed to complete document download');
    } finally {
      setLoading(false);
    }
  };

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
        data={results}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <View>
                <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.subject_name || 'Subject'}</Text>
                <Text style={{ color: tokens.colors.textSecondary, fontSize: 12 }}>Grade: {item.grade || 'N/A'}</Text>
              </View>
              <Text style={[styles.score, { color: tokens.colors.primary }]}>{item.marks_obtained || 0} / {item.max_marks || 100}</Text>
            </View>
            <TouchableOpacity 
              style={[styles.downloadBtn, { borderColor: tokens.colors.primary }]}
              onPress={() => downloadReportCard(item.id)}
            >
              <MaterialCommunityIcons name="file-download" size={16} color={tokens.colors.primary} />
              <Text style={{ color: tokens.colors.primary, fontWeight: 'bold', fontSize: 12 }}> Download Report Card</Text>
            </TouchableOpacity>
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
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  title: { fontSize: 16, fontWeight: 'bold' },
  score: { fontSize: 18, fontWeight: 'bold' },
  downloadBtn: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', paddingVertical: 8, borderWidth: 1, borderRadius: 8 },
});
