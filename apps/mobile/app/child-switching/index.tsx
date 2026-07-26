import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Alert } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_CHILDREN = [
  { id: '1', name: 'Bobby Doe', class: 'Class 10A', rollNo: '102' },
  { id: '2', name: 'Sally Doe', class: 'Class 7C', rollNo: '708' },
];

export default function ChildSwitchingScreen() {
  const { tokens } = useMobileTenant();
  const [selectedChildId, setSelectedChildId] = useState('1');

  const handleSelect = (child: typeof MOCK_CHILDREN[0]) => {
    setSelectedChildId(child.id);
    Alert.alert('Child Switched', `Active dashboard updated for ${child.name}`);
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={MOCK_CHILDREN}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <TouchableOpacity 
            style={[
              styles.card, 
              { 
                backgroundColor: tokens.colors.surface, 
                borderColor: selectedChildId === item.id ? tokens.colors.primary : tokens.colors.border,
                borderWidth: selectedChildId === item.id ? 2 : 1
              }
            ]}
            onPress={() => handleSelect(item)}
          >
            <View style={styles.header}>
              <MaterialCommunityIcons name="account" size={24} color={tokens.colors.primary} />
              <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>{item.name}</Text>
              {selectedChildId === item.id && (
                <MaterialCommunityIcons name="check-circle" size={24} color={tokens.colors.primary} />
              )}
            </View>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Class: {item.class} | Roll No: {item.rollNo}</Text>
          </TouchableOpacity>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  list: {
    padding: 16,
  },
  card: {
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  name: {
    fontSize: 18,
    fontWeight: 'bold',
    marginLeft: 12,
    flex: 1,
  },
  detail: {
    fontSize: 14,
  },
});
