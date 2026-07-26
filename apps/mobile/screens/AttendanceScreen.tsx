import React, { useState, useEffect } from 'react';
import { View, Text, FlatList, StyleSheet } from 'react-native';

export default function AttendanceScreen() {
  const [records, setRecords] = useState<{ id: string; date: string; status: string }[]>([]);

  useEffect(() => {
    // Mocking an API call
    setTimeout(() => {
      setRecords([
        { id: '1', date: '2026-07-18', status: 'Present' },
        { id: '2', date: '2026-07-17', status: 'Absent' },
        { id: '3', date: '2026-07-16', status: 'Present' },
      ]);
    }, 1000);
  }, []);

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Attendance Records</Text>
      <FlatList
        data={records}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <View style={styles.recordItem}>
            <Text style={styles.date}>{item.date}</Text>
            <Text style={[styles.status, item.status === 'Present' ? styles.present : styles.absent]}>
              {item.status}
            </Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: '#fff',
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
  },
  recordItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 15,
    borderBottomWidth: 1,
    borderBottomColor: '#eee',
  },
  date: {
    fontSize: 16,
  },
  status: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  present: {
    color: 'green',
  },
  absent: {
    color: 'red',
  },
});
