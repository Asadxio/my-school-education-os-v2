import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'];

const MOCK_TIMETABLE: Record<string, any[]> = {
  Mon: [
    { id: '1', time: '09:00 AM - 10:00 AM', subject: 'Mathematics', teacher: 'Mr. John Smith', room: 'Room 204' },
    { id: '2', time: '10:15 AM - 11:15 AM', subject: 'Physics', teacher: 'Dr. Robert Carter', room: 'Lab 1' },
  ],
  Tue: [
    { id: '1', time: '09:00 AM - 10:00 AM', subject: 'English', teacher: 'Mrs. Emily Davis', room: 'Room 102' },
  ],
  Wed: [
    { id: '1', time: '09:00 AM - 10:00 AM', subject: 'Chemistry', teacher: 'Dr. Robert Carter', room: 'Lab 2' },
  ],
  Thu: [
    { id: '1', time: '11:30 AM - 12:30 PM', subject: 'History', teacher: 'Mrs. Emily Davis', room: 'Room 205' },
  ],
  Fri: [
    { id: '1', time: '09:00 AM - 10:00 AM', subject: 'Mathematics', teacher: 'Mr. John Smith', room: 'Room 204' },
  ],
};

export default function TimetableScreen() {
  const { tokens } = useMobileTenant();
  const [selectedDay, setSelectedDay] = useState('Mon');

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <View style={styles.daysContainer}>
        {DAYS.map(day => (
          <TouchableOpacity 
            key={day} 
            style={[
              styles.dayTab, 
              { 
                borderColor: tokens.colors.primary, 
                backgroundColor: selectedDay === day ? tokens.colors.primary : 'transparent' 
              }
            ]}
            onPress={() => setSelectedDay(day)}
          >
            <Text style={[
              styles.dayTabText, 
              { color: selectedDay === day ? '#fff' : tokens.colors.textPrimary }
            ]}>
              {day}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      <FlatList
        data={MOCK_TIMETABLE[selectedDay] || []}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Text style={{ color: tokens.colors.textSecondary }}>No classes scheduled for today.</Text>
          </View>
        }
        renderItem={({ item }) => (
          <View style={[styles.card, { backgroundColor: tokens.colors.surface, borderColor: tokens.colors.border }]}>
            <Text style={[styles.time, { color: tokens.colors.primary }]}>{item.time}</Text>
            <Text style={[styles.subject, { color: tokens.colors.textPrimary }]}>{item.subject}</Text>
            <Text style={[styles.detail, { color: tokens.colors.textSecondary }]}>Teacher: {item.teacher} | {item.room}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  daysContainer: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    padding: 16,
  },
  dayTab: {
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderRadius: 20,
    borderWidth: 1,
  },
  dayTabText: {
    fontSize: 14,
    fontWeight: 'bold',
  },
  list: {
    padding: 16,
  },
  card: {
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
  },
  time: {
    fontSize: 14,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  subject: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  detail: {
    fontSize: 14,
  },
  emptyContainer: {
    alignItems: 'center',
    padding: 40,
  },
});
