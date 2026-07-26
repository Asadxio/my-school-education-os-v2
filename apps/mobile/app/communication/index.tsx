import React, { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TextInput, TouchableOpacity } from 'react-native';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { MaterialCommunityIcons } from '@expo/vector-icons';

const MOCK_MESSAGES = [
  { id: '1', sender: 'Mr. John Smith (Math Teacher)', content: 'Hello, I wanted to discuss Bobby\'s performance in the recent algebra quiz.', timestamp: '10:30 AM' },
  { id: '2', sender: 'You', content: 'Sure, I am available this Friday afternoon. Can we schedule a call?', timestamp: '10:45 AM' },
];

export default function CommunicationScreen() {
  const { tokens } = useMobileTenant();
  const [messages, setMessages] = useState(MOCK_MESSAGES);
  const [input, setInput] = useState('');

  const handleSend = () => {
    if (!input.trim()) return;
    const newMsg = {
      id: Date.now().toString(),
      sender: 'You',
      content: input,
      timestamp: 'Just Now',
    };
    setMessages([...messages, newMsg]);
    setInput('');
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <FlatList
        data={messages}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => (
          <View style={[
            styles.bubble, 
            { 
              backgroundColor: item.sender === 'You' ? tokens.colors.primary : tokens.colors.surface,
              alignSelf: item.sender === 'You' ? 'flex-end' : 'flex-start',
              borderColor: tokens.colors.border,
            }
          ]}>
            <Text style={[
              styles.sender, 
              { color: item.sender === 'You' ? '#E0E7FF' : tokens.colors.textSecondary }
            ]}>
              {item.sender}
            </Text>
            <Text style={[
              styles.content, 
              { color: item.sender === 'You' ? '#fff' : tokens.colors.textPrimary }
            ]}>
              {item.content}
            </Text>
            <Text style={[
              styles.timestamp, 
              { color: item.sender === 'You' ? '#C7D2FE' : tokens.colors.textSecondary }
            ]}>
              {item.timestamp}
            </Text>
          </View>
        )}
      />

      <View style={[styles.inputRow, { borderTopColor: tokens.colors.border, backgroundColor: tokens.colors.surface }]}>
        <TextInput
          style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Type your message here..."
          placeholderTextColor={tokens.colors.textSecondary}
          value={input}
          onChangeText={setInput}
        />
        <TouchableOpacity style={[styles.sendButton, { backgroundColor: tokens.colors.primary }]} onPress={handleSend}>
          <MaterialCommunityIcons name="send" size={20} color="#fff" />
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  list: {
    padding: 16,
    paddingBottom: 80,
  },
  bubble: {
    padding: 12,
    borderRadius: 16,
    marginBottom: 12,
    maxWidth: '80%',
    borderWidth: 1,
  },
  sender: {
    fontSize: 12,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  content: {
    fontSize: 15,
    lineHeight: 20,
  },
  timestamp: {
    fontSize: 10,
    marginTop: 4,
    textAlign: 'right',
  },
  inputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 12,
    borderTopWidth: 1,
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
  },
  input: {
    flex: 1,
    borderWidth: 1,
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 8,
    fontSize: 16,
    marginRight: 8,
  },
  sendButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
