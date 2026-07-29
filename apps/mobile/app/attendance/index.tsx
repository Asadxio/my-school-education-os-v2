import React, { useState, useEffect, useCallback } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, RefreshControl, Button, Alert } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { Spinner } from '../../src/components/ui/Spinner';

export default function AttendanceScreen() {
  const { tokens } = useMobileTenant();
  const [role, setRole] = useState('');
  const [loading, setLoading] = useState(true);
  const [records, setRecords] = useState<any[]>([]);
  const [students, setStudents] = useState<any[]>([]);
  const [marking, setMarking] = useState<Record<string, string>>({});
  const [refreshing, setRefreshing] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const storedRole = await AsyncStorage.getItem('userRole') || 'student';
      setRole(storedRole);

      if (storedRole === 'teacher') {
        // Teacher loads student list to mark attendance
        const res = await mobileEnterpriseFetch<any>('/api/v1/students/search?limit=50');
        if (res.success && res.data) {
          const list = res.data.items || res.data || [];
          setStudents(list);
          const initialMarking: Record<string, string> = {};
          list.forEach((s: any) => {
            initialMarking[s.id] = 'PRESENT';
          });
          setMarking(initialMarking);
        }
      } else {
        // Student/Parent loads attendance logs
        const studentId = storedRole === 'student' ? 'my_student_id' : 'child_student_id';
        const res = await mobileEnterpriseFetch<any>(`/api/v1/attendance/records?person_id=${studentId}&limit=50`);
        if (res.success && res.data) {
          setRecords(res.data.items || res.data || []);
        }
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to fetch attendance data');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleMarkChange = (studentId: string, status: 'PRESENT' | 'ABSENT' | 'LATE') => {
    setMarking(prev => ({ ...prev, [studentId]: status }));
  };

  const submitAttendance = async () => {
    setLoading(true);
    try {
      const payload = {
        date: new Date().toISOString().split('T')[0],
        records: Object.keys(marking).map(sid => ({
          person_id: sid,
          person_type: 'STUDENT',
          status: marking[sid]
        }))
      };
      
      const res = await mobileEnterpriseFetch('/api/v1/attendance/records/bulk', {
        method: 'POST',
        body: JSON.stringify(payload),
        allowOfflineQueue: true // Support offline mode queue sync
      });

      if (res.success) {
        Alert.alert('Success', 'Attendance records marked successfully.');
      } else {
        Alert.alert('Offline Queue', 'No internet connection. Request queued for background sync.');
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to submit attendance');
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

  if (role === 'teacher') {
    return (
      <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
        <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Mark Today's Attendance</Text>
        <FlatList
          data={students}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
          renderItem={({ item }) => (
            <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.first_name} {item.last_name}</Text>
              <View style={styles.btnRow}>
                {(['PRESENT', 'ABSENT', 'LATE'] as const).map(status => (
                  <TouchableOpacity
                    key={status}
                    style={[
                      styles.markBtn,
                      marking[item.id] === status ? { backgroundColor: tokens.colors.primary } : { borderColor: tokens.colors.border, borderWidth: 1 }
                    ]}
                    onPress={() => handleMarkChange(item.id, status)}
                  >
                    <Text style={{ color: marking[item.id] === status ? '#fff' : tokens.colors.textSecondary, fontWeight: 'bold', fontSize: 12 }}>
                      {status}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            </View>
          )}
        />
        <TouchableOpacity style={[styles.submitBtn, { backgroundColor: tokens.colors.primary }]} onPress={submitAttendance}>
          <Text style={styles.submitText}>Submit Attendance</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={records}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <View style={styles.cardHeader}>
              <Text style={[styles.date, { color: tokens.colors.textPrimary }]}>{item.date}</Text>
              <View style={[
                styles.badge,
                { backgroundColor: item.status === 'PRESENT' ? tokens.colors.success + '20' : tokens.colors.error + '20' }
              ]}>
                <Text style={{ color: item.status === 'PRESENT' ? tokens.colors.success : tokens.colors.error, fontWeight: 'bold' }}>
                  {item.status}
                </Text>
              </View>
            </View>
            <Text style={{ color: tokens.colors.textSecondary, fontSize: 13 }}>Subject: {item.subject_name || 'General'}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  title: { fontSize: 18, fontWeight: 'bold', margin: 16, marginBottom: 8 },
  list: { padding: 16 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  name: { fontSize: 16, fontWeight: 'bold', marginBottom: 12 },
  btnRow: { flexDirection: 'row', gap: 8 },
  markBtn: { flex: 1, paddingVertical: 8, borderRadius: 8, alignItems: 'center' },
  submitBtn: { padding: 16, margin: 16, borderRadius: 8, alignItems: 'center' },
  submitText: { color: '#fff', fontSize: 16, fontWeight: 'bold' },
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 },
  date: { fontSize: 16, fontWeight: '600' },
  badge: { paddingHorizontal: 8, paddingVertical: 4, borderRadius: 8 },
});
