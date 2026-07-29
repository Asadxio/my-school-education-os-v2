import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Alert } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { mobileEnterpriseFetch } from '../../src/lib/api-client';
import { Spinner } from '../../src/components/ui/Spinner';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function ChildSwitchingScreen() {
  const { tokens } = useMobileTenant();
  const [loading, setLoading] = useState(true);
  const [children, setChildren] = useState<any[]>([]);
  const [activeChildId, setActiveChildId] = useState('');

  const loadData = async () => {
    setLoading(true);
    try {
      const activeId = await AsyncStorage.getItem('activeChildStudentId') || '';
      setActiveChildId(activeId);

      // Search student directory for linked guardians
      const res = await mobileEnterpriseFetch<any>('/api/v1/students/search?limit=10');
      if (res.success && res.data) {
        const list = res.data.items || res.data || [];
        setChildren(list);
        
        if (!activeId && list.length > 0) {
          await AsyncStorage.setItem('activeChildStudentId', list[0].id);
          setActiveChildId(list[0].id);
        }
      }
    } catch (e) {
      Alert.alert('Error', 'Failed to load children profiles');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const switchChild = async (childId: string, name: string) => {
    try {
      await AsyncStorage.setItem('activeChildStudentId', childId);
      setActiveChildId(childId);
      Alert.alert('Active Student Switched', `Now viewing details for ${name}`);
    } catch (e) {
      Alert.alert('Error', 'Failed to switch child session');
    }
  };

  if (loading) {
    return (
      <View style={[styles.center, { backgroundColor: tokens.colors.background }]}>
        <Spinner size="large" />
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Select Child Profile</Text>
      <FlatList
        data={children}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <TouchableOpacity 
            style={[
              styles.card, 
              { backgroundColor: tokens.colors.surface },
              activeChildId === item.id ? { borderColor: tokens.colors.primary, borderWidth: 2 } : { borderColor: tokens.colors.border, borderWidth: 1 }
            ]}
            onPress={() => switchChild(item.id, `${item.first_name} ${item.last_name}`)}
          >
            <View style={styles.cardContent}>
              <MaterialCommunityIcons 
                name="account-child" 
                size={36} 
                color={activeChildId === item.id ? tokens.colors.primary : tokens.colors.textSecondary} 
              />
              <View style={{ flex: 1, marginLeft: 12 }}>
                <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.first_name} {item.last_name}</Text>
                <Text style={{ color: tokens.colors.textSecondary, fontSize: 13 }}>Roll No: {item.roll_number || 'N/A'}</Text>
              </View>
              {activeChildId === item.id && (
                <MaterialCommunityIcons name="check-circle" size={24} color={tokens.colors.success} />
              )}
            </View>
          </TouchableOpacity>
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
  card: { padding: 16, borderRadius: 12, marginBottom: 12 },
  cardContent: { flexDirection: 'row', alignItems: 'center' },
  name: { fontSize: 16, fontWeight: 'bold' },
});
