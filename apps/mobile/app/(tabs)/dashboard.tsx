import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView, ActivityIndicator } from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

interface ModuleItem {
  id: string;
  title: string;
  icon: string;
  route: string;
}

const ROLE_MODULES: Record<'admin' | 'teacher' | 'student' | 'parent', ModuleItem[]> = {
  admin: [
    { id: 'attendance', title: 'Attendance', icon: 'calendar-check', route: '/attendance' },
    { id: 'fees', title: 'Fees', icon: 'cash', route: '/fees' },
    { id: 'users', title: 'Users', icon: 'account-multiple', route: '/users' },
    { id: 'schools', title: 'Schools', icon: 'domain', route: '/schools' },
    { id: 'teachers', title: 'Teachers', icon: 'account-tie', route: '/teachers' },
    { id: 'students', title: 'Students', icon: 'account-school', route: '/students' },
    { id: 'timetable', title: 'Timetable', icon: 'clock-outline', route: '/timetable' },
    { id: 'exams', title: 'Exams', icon: 'file-document-edit-outline', route: '/exams' },
    { id: 'reports', title: 'Reports', icon: 'chart-bar', route: '/reports' },
    { id: 'library', title: 'Library', icon: 'book-open-page-variant', route: '/library' },
    { id: 'notifications', title: 'Notifications', icon: 'bell-outline', route: '/(tabs)/notifications' },
    { id: 'settings', title: 'Settings', icon: 'cog-outline', route: '/settings' },
    { id: 'offline', title: 'Offline Sync', icon: 'sync', route: '/offline' },
  ],
  teacher: [
    { id: 'classes', title: 'Classes', icon: 'google-classroom', route: '/classes' },
    { id: 'attendance', title: 'Attendance', icon: 'calendar-check', route: '/attendance' },
    { id: 'homework', title: 'Homework', icon: 'book-open-variant', route: '/homework' },
    { id: 'exams', title: 'Exams', icon: 'file-document-edit-outline', route: '/exams' },
    { id: 'students', title: 'Students', icon: 'account-school', route: '/students' },
    { id: 'timetable', title: 'Timetable', icon: 'clock-outline', route: '/timetable' },
    { id: 'announcements', title: 'Announcements', icon: 'bullhorn-outline', route: '/announcements' },
    { id: 'offline', title: 'Offline Sync', icon: 'sync', route: '/offline' },
  ],
  student: [
    { id: 'attendance', title: 'Attendance', icon: 'calendar-check', route: '/attendance' },
    { id: 'homework', title: 'Homework', icon: 'book-open-variant', route: '/homework' },
    { id: 'exams', title: 'Exams', icon: 'file-document-edit-outline', route: '/exams' },
    { id: 'results', title: 'Results', icon: 'school', route: '/results' },
    { id: 'timetable', title: 'Timetable', icon: 'clock-outline', route: '/timetable' },
    { id: 'fees', title: 'Fees', icon: 'cash', route: '/fees' },
    { id: 'library', title: 'Library', icon: 'book-open-page-variant', route: '/library' },
    { id: 'notifications', title: 'Notifications', icon: 'bell-outline', route: '/(tabs)/notifications' },
    { id: 'offline', title: 'Offline Sync', icon: 'sync', route: '/offline' },
  ],
  parent: [
    { id: 'child-switching', title: 'Child Switch', icon: 'account-switch', route: '/child-switching' },
    { id: 'attendance', title: 'Attendance', icon: 'calendar-check', route: '/attendance' },
    { id: 'homework', title: 'Homework', icon: 'book-open-variant', route: '/homework' },
    { id: 'results', title: 'Results', icon: 'school', route: '/results' },
    { id: 'fees', title: 'Fees', icon: 'cash', route: '/fees' },
    { id: 'timetable', title: 'Timetable', icon: 'clock-outline', route: '/timetable' },
    { id: 'notifications', title: 'Notifications', icon: 'bell-outline', route: '/(tabs)/notifications' },
    { id: 'communication', title: 'Messages', icon: 'message-text-outline', route: '/communication' },
    { id: 'offline', title: 'Offline Sync', icon: 'sync', route: '/offline' },
  ],
};

export default function DashboardScreen() {
  const router = useRouter();
  const { tokens } = useMobileTenant();
  const [role, setRole] = useState<'admin' | 'teacher' | 'student' | 'parent' | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadRole = async () => {
      try {
        const storedRole = await AsyncStorage.getItem('userRole');
        setRole((storedRole as any) || 'student');
      } catch {
        setRole('student');
      } finally {
        setLoading(false);
      }
    };
    loadRole();
  }, []);

  if (loading) {
    return (
      <View style={[styles.loadingContainer, { backgroundColor: tokens.colors.background }]}>
        <ActivityIndicator size="large" color={tokens.colors.primary} />
      </View>
    );
  }

  const modules = ROLE_MODULES[role || 'student'];

  return (
    <ScrollView style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.header}>
        <Text style={[styles.greeting, { color: tokens.colors.textPrimary }]}>Welcome back!</Text>
        <Text style={[styles.subtitle, { color: tokens.colors.textSecondary }]}>
          Logged in as {role?.toUpperCase()} • Quick Access Menu
        </Text>
      </View>

      <View style={styles.grid}>
        {modules.map((mod) => (
          <TouchableOpacity
            key={mod.id}
            style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}
            onPress={() => router.push(mod.route as any)}
          >
            <View style={[styles.iconContainer, { backgroundColor: tokens.colors.primary + '20' }]}>
              <MaterialCommunityIcons name={mod.icon as any} size={32} color={tokens.colors.primary} />
            </View>
            <Text style={[styles.cardTitle, { color: tokens.colors.textPrimary }]}>{mod.title}</Text>
          </TouchableOpacity>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    padding: 20,
    paddingTop: 30,
  },
  greeting: {
    fontSize: 28,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    padding: 10,
    justifyContent: 'space-between',
  },
  card: {
    width: '46%',
    aspectRatio: 1,
    margin: '2%',
    borderRadius: 16,
    padding: 16,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  iconContainer: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 12,
  },
  cardTitle: {
    fontSize: 14,
    fontWeight: '600',
    textAlign: 'center',
  },
});
