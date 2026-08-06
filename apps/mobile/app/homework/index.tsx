import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity, RefreshControl, Alert } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function HomeworkScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [role, setRole] = useState('');
  const [assignments, setAssignments] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);
  
  // Creation form (teacher only)
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');

  const loadData = async () => {
    setLoading(true);
    try {
      const storedRole = await AsyncStorage.getItem('userRole') || 'student';
      setRole(storedRole);
      
      const res = await mobileEnterpriseFetch<any>('/api/v1/lms/coursework?campus_id=campus_01&tenant_id=default');
      if (Array.isArray(res) || res.success || res.id || (res.success !== false && !res.error_code)) {
        setAssignments(Array.isArray(res) ? res : (res.data?.items || res.data || []));
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load assignments');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async () => {
    if (!title || !description) {
      Alert.alert('Validation Error', 'Please complete title and instruction fields.');
      return;
    }
    
    setLoading(true);
    try {
      const userId = await AsyncStorage.getItem('userId') || 'usr_teacher_01';
      const payload = {
        campus_id: 'campus_01',
        title,
        description,
        subject_id: 'subj_math_01',
        class_id: 'cls_10_01',
        section_id: 'sec_a_01',
        teacher_id: userId,
        due_date: new Date(Date.now() + 86400000 * 3).toISOString(), // 3 days from now
        max_marks: 100,
        coursework_type: 'HOMEWORK',
      };
      
      const res = await mobileEnterpriseFetch('/api/v1/lms/coursework?tenant_id=default', {
        method: 'POST',
        body: JSON.stringify(payload),
        allowOfflineQueue: true // Support offline creation
      });

      if (res && (res.success || res.id || (res.success !== false && !res.error_code))) {
        Alert.alert('Success', 'Homework assignment created.');
        setTitle('');
        setDescription('');
        loadData();
      } else {
        Alert.alert('Offline Queue', 'Mutations stored locally. Background sync pending.');
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to publish assignment');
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
      {role === 'teacher' && (
        <View style={[styles.form, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
          <Text style={[styles.formTitle, { color: tokens.colors.textPrimary }]}>Create Assignment</Text>
          <TextInput
            style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
            placeholder="Assignment Title"
            placeholderTextColor={tokens.colors.textSecondary}
            value={title}
            onChangeText={setTitle}
          />
          <TextInput
            style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary, height: 60 }]}
            placeholder="Instructions / Description"
            placeholderTextColor={tokens.colors.textSecondary}
            value={description}
            onChangeText={setDescription}
            multiline
          />
          <TouchableOpacity style={[styles.btn, { backgroundColor: tokens.colors.primary }]} onPress={handleCreate}>
            <Text style={styles.btnText}>Publish Assignment</Text>
          </TouchableOpacity>
        </View>
      )}

      <FlatList
        data={assignments}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadData} colors={[tokens.colors.primary]} />}
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <Text style={[styles.cardTitle, { color: tokens.colors.textPrimary }]}>{item.title}</Text>
            <Text style={[styles.cardDesc, { color: tokens.colors.textSecondary }]}>{item.description}</Text>
            <View style={styles.cardFooter}>
              <MaterialCommunityIcons name="calendar-range" size={16} color={tokens.colors.primary} />
              <Text style={[styles.dateText, { color: tokens.colors.textSecondary }]}> Due: {item.due_date || 'No deadline'}</Text>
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
  form: { padding: 16, margin: 16, borderRadius: 12, borderWidth: 1 },
  formTitle: { fontSize: 16, fontWeight: 'bold', marginBottom: 12 },
  input: { borderWidth: 1, borderRadius: 8, padding: 12, marginBottom: 10, fontSize: 14 },
  btn: { padding: 12, borderRadius: 8, alignItems: 'center' },
  btnText: { color: '#fff', fontWeight: 'bold' },
  list: { padding: 16, paddingTop: 0 },
  card: { padding: 16, borderRadius: 12, marginBottom: 12, borderWidth: 1 },
  cardTitle: { fontSize: 16, fontWeight: 'bold', marginBottom: 6 },
  cardDesc: { fontSize: 14, marginBottom: 10 },
  cardFooter: { flexDirection: 'row', alignItems: 'center' },
  dateText: { fontSize: 12 },
});
