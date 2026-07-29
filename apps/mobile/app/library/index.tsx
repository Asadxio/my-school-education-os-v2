import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, Modal, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function LibraryScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [books, setBooks] = useState<any[]>([]);
  const [isScannerOpen, setIsScannerOpen] = useState(false);

  const fetchBooks = async (query = '') => {
    setLoading(true);
    try {
      const url = query ? `/api/v1/library/search?q=${encodeURIComponent(query)}` : '/api/v1/library/books';
      const res = await mobileEnterpriseFetch<any>(url);
      if (res.success && res.data) {
        setBooks(res.data.items || res.data || []);
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load library catalog');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBooks();
  }, []);

  const handleSearch = () => {
    fetchBooks(search);
  };

  const simulateQRScan = async () => {
    setIsScannerOpen(false);
    setLoading(true);
    try {
      // Simulate QR/Barcode scanning match by fetching first book
      const res = await mobileEnterpriseFetch<any>('/api/v1/library/books?limit=1');
      if (res.success && res.data && res.data.length > 0) {
        const book = res.data[0];
        Alert.alert('QR Code Recognized', `Book Title: ${book.title}\nAuthor: ${book.author}\nStatus: ${book.status}`);
      } else {
        Alert.alert('Scan Result', 'Scanned barcode code matches no catalog resources.');
      }
    } catch (e) {
      Alert.alert('Scan Error', 'Invalid QR code signature');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.searchRow}>
        <TextInput
          style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Search catalog..."
          placeholderTextColor={tokens.colors.textSecondary}
          value={search}
          onChangeText={setSearch}
          onSubmitEditing={handleSearch}
        />
        <TouchableOpacity style={[styles.scanBtn, { backgroundColor: tokens.colors.primary }]} onPress={() => setIsScannerOpen(true)}>
          <MaterialCommunityIcons name="qrcode-scan" size={20} color="#fff" />
        </TouchableOpacity>
      </View>

      {loading ? (
        <View style={styles.center}><Spinner size="large" /></View>
      ) : (
        <FlatList
          data={books}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          renderItem={({ item }) => (
            <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
              <View style={styles.cardHeader}>
                <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
                <View style={[
                  styles.badge,
                  { backgroundColor: item.status === 'Available' ? tokens.colors.success + '20' : tokens.colors.error + '20' }
                ]}>
                  <Text style={{ color: item.status === 'Available' ? tokens.colors.success : tokens.colors.error, fontSize: 11, fontWeight: 'bold' }}>
                    {item.status || 'Available'}
                  </Text>
                </View>
              </View>
              <Text style={[styles.author, { color: tokens.colors.textSecondary }]}>By {item.author}</Text>
              <Text style={[styles.copies, { color: tokens.colors.textSecondary }]}>Copies Available: {item.copies || 1}</Text>
            </View>
          )}
        />
      )}

      {/* Simulated Scanner Modal */}
      <Modal visible={isScannerOpen} animationType="slide" transparent>
        <View style={styles.scannerOverlay}>
          <View style={[styles.scannerContainer, { backgroundColor: tokens.colors.surface }]}>
            <Text style={[styles.scannerTitle, { color: tokens.colors.textPrimary }]}>Position QR/Barcode inside frame</Text>
            <View style={[styles.scannerFrame, { borderColor: tokens.colors.primary }]} />
            <View style={styles.scannerActions}>
              <TouchableOpacity style={[styles.btn, { backgroundColor: tokens.colors.primary }]} onPress={simulateQRScan}>
                <Text style={styles.btnText}>Capture QR Code</Text>
              </TouchableOpacity>
              <TouchableOpacity style={[styles.btn, { borderColor: tokens.colors.error, borderWidth: 1 }]} onPress={() => setIsScannerOpen(false)}>
                <Text style={{ color: tokens.colors.error, fontWeight: 'bold' }}>Cancel</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center', marginTop: 32 },
  searchRow: { flexDirection: 'row', padding: 16, gap: 10 },
  input: { flex: 1, borderWidth: 1, borderRadius: 8, padding: 12, fontSize: 16 },
  scanBtn: { padding: 14, borderRadius: 8, justifyContent: 'center', alignItems: 'center' },
  list: { padding: 16, paddingTop: 0 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  title: { fontSize: 16, fontWeight: 'bold', flex: 1, marginRight: 8 },
  badge: { paddingHorizontal: 8, paddingVertical: 4, borderRadius: 6 },
  author: { fontSize: 14, marginBottom: 4 },
  copies: { fontSize: 12 },
  scannerOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.8)', justifyContent: 'center', alignItems: 'center' },
  scannerContainer: { width: '85%', padding: 24, borderRadius: 16, alignItems: 'center' },
  scannerTitle: { fontSize: 16, fontWeight: 'bold', marginBottom: 24 },
  scannerFrame: { width: 220, height: 220, borderWidth: 3, borderStyle: 'dashed', borderRadius: 8, marginBottom: 24 },
  scannerActions: { flexDirection: 'row', gap: 12 },
  btn: { paddingHorizontal: 20, paddingVertical: 10, borderRadius: 8 },
  btnText: { color: '#fff', fontWeight: 'bold' },
});
