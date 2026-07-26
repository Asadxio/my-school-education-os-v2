import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

export default function ProfileScreen() {
  const router = useRouter();
  const { tokens } = useMobileTenant();
  const [role, setRole] = useState<string>('student');

  useEffect(() => {
    const fetchRole = async () => {
      const storedRole = await AsyncStorage.getItem('userRole');
      if (storedRole) {
        setRole(storedRole);
      }
    };
    fetchRole();
  }, []);

  const handleLogout = async () => {
    await AsyncStorage.removeItem('userToken');
    await AsyncStorage.removeItem('userRole');
    router.replace('/auth/login');
  };

  const switchRoleDev = async (newRole: string) => {
    try {
      await AsyncStorage.setItem('userRole', newRole);
      setRole(newRole);
      Alert.alert('Role Switched', `Active role updated to ${newRole.toUpperCase()}. Please reload the dashboard.`);
    } catch {
      Alert.alert('Error', 'Failed to update active role');
    }
  };

  return (
    <ScrollView style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.header}>
        <View style={[styles.avatar, { backgroundColor: tokens.colors.primary }]}>
          <Text style={styles.avatarText}>JD</Text>
        </View>
        <Text style={[styles.name, { color: tokens.colors.textPrimary }]}>John Doe</Text>
        <Text style={[styles.role, { color: tokens.colors.textSecondary }]}>
          {role.toUpperCase()} • Enterprise Member
        </Text>
      </View>

      <View style={styles.section}>
        <TouchableOpacity style={[styles.menuItem, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
          <MaterialCommunityIcons name="account-edit" size={24} color={tokens.colors.primary} />
          <Text style={[styles.menuText, { color: tokens.colors.textPrimary }]}>Edit Profile</Text>
          <MaterialCommunityIcons name="chevron-right" size={24} color={tokens.colors.textSecondary} />
        </TouchableOpacity>

        <TouchableOpacity style={[styles.menuItem, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]} onPress={() => router.push('/settings')}>
          <MaterialCommunityIcons name="cog" size={24} color={tokens.colors.primary} />
          <Text style={[styles.menuText, { color: tokens.colors.textPrimary }]}>Settings</Text>
          <MaterialCommunityIcons name="chevron-right" size={24} color={tokens.colors.textSecondary} />
        </TouchableOpacity>
      </View>

      {__DEV__ && (
        <View style={styles.debugSection}>
          <Text style={[styles.debugTitle, { color: tokens.colors.warning }]}>
            🛠️ Dev QA - Switch Active Interface
          </Text>
          <View style={styles.debugRow}>
            {(['admin', 'teacher', 'student', 'parent'] as const).map((r) => (
              <TouchableOpacity
                key={r}
                style={[
                  styles.debugChip,
                  {
                    borderColor: tokens.colors.warning,
                    backgroundColor: role === r ? tokens.colors.warning + '20' : 'transparent',
                  },
                ]}
                onPress={() => switchRoleDev(r)}
              >
                <Text style={[styles.debugChipText, { color: tokens.colors.warning }]}>
                  {r.toUpperCase()}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      )}

      <TouchableOpacity
        style={[styles.logoutButton, { backgroundColor: tokens.colors.error }]}
        onPress={handleLogout}
      >
        <MaterialCommunityIcons name="logout" size={24} color="#fff" />
        <Text style={styles.logoutText}>Logout</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    alignItems: 'center',
    padding: 32,
  },
  avatar: {
    width: 100,
    height: 100,
    borderRadius: 50,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 16,
  },
  avatarText: {
    fontSize: 36,
    color: '#fff',
    fontWeight: 'bold',
  },
  name: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  role: {
    fontSize: 16,
  },
  section: {
    padding: 16,
  },
  menuItem: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
  },
  menuText: {
    flex: 1,
    fontSize: 16,
    fontWeight: '500',
    marginLeft: 16,
  },
  debugSection: {
    margin: 16,
    padding: 16,
    borderWidth: 1,
    borderColor: '#F59E0B',
    borderRadius: 12,
    borderStyle: 'dashed',
  },
  debugTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 12,
  },
  debugRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-around',
  },
  debugChip: {
    borderWidth: 1,
    borderRadius: 16,
    paddingVertical: 6,
    paddingHorizontal: 12,
    margin: 4,
  },
  debugChipText: {
    fontSize: 11,
    fontWeight: 'bold',
  },
  logoutButton: {
    flexDirection: 'row',
    alignItems: 'center',
    margin: 16,
    padding: 16,
    borderRadius: 12,
    justifyContent: 'center',
  },
  logoutText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
    marginLeft: 12,
  },
});
