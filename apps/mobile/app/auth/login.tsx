import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';

export default function LoginScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const { tokens } = useMobileTenant();

  const handleLogin = async () => {
    if (!email || !password) {
      Alert.alert('Error', 'Please fill in all fields');
      return;
    }
    
    setLoading(true);
    try {
      // In production, try real auth endpoint
      const response = await fetch(
        `http://localhost:8081/realms/my-school-os/protocol/openid-connect/token`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: `client_id=my-school-app&username=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}&grant_type=password`
        }
      );
      
      if (response.ok) {
        const data = await response.json();
        await AsyncStorage.setItem('userToken', data.access_token);
        
        // Infer role from email
        let role = 'student';
        if (email.includes('admin')) role = 'admin';
        else if (email.includes('teacher')) role = 'teacher';
        else if (email.includes('parent')) role = 'parent';
        
        await AsyncStorage.setItem('userRole', role);
        router.replace('/(tabs)/dashboard');
      } else {
        // Fallback for development if Keycloak is unreachable
        if (__DEV__) {
          let role = 'student';
          if (email.includes('admin')) role = 'admin';
          else if (email.includes('teacher')) role = 'teacher';
          else if (email.includes('parent')) role = 'parent';
          
          await AsyncStorage.setItem('userToken', 'dummy-token-prod-fallback');
          await AsyncStorage.setItem('userRole', role);
          router.replace('/(tabs)/dashboard');
        } else {
          throw new Error('Invalid credentials or authentication server unreachable');
        }
      }
    } catch (error) {
      Alert.alert('Authentication Failed', error instanceof Error ? error.message : 'Please check your connection and try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleDebugLogin = async (role: 'admin' | 'teacher' | 'student' | 'parent') => {
    setLoading(true);
    try {
      await new Promise(resolve => setTimeout(resolve, 500));
      await AsyncStorage.setItem('userToken', `dummy-token-${role}`);
      await AsyncStorage.setItem('userRole', role);
      router.replace('/(tabs)/dashboard');
    } catch {
      Alert.alert('Error', 'Failed to store debug role');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={[styles.container, { backgroundColor: tokens.colors.background }]}>
      <Text style={[styles.title, { color: tokens.colors.textPrimary }]}>Education OS</Text>
      <Text style={[styles.subtitle, { color: tokens.colors.textSecondary }]}>Sign in to your account</Text>
      
      <View style={styles.inputContainer}>
        <TextInput
          style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Email"
          placeholderTextColor={tokens.colors.textSecondary}
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          keyboardType="email-address"
        />
        <TextInput
          style={[styles.input, { borderColor: tokens.colors.border, color: tokens.colors.textPrimary }]}
          placeholder="Password"
          placeholderTextColor={tokens.colors.textSecondary}
          value={password}
          onChangeText={setPassword}
          secureTextEntry
        />
      </View>

      <TouchableOpacity
        style={[styles.button, { backgroundColor: tokens.colors.primary }]}
        onPress={handleLogin}
        disabled={loading}
      >
        {loading ? (
          <ActivityIndicator color="#fff" />
        ) : (
          <Text style={styles.buttonText}>Login</Text>
        )}
      </TouchableOpacity>

      {__DEV__ && (
        <View style={styles.debugContainer}>
          <Text style={[styles.debugTitle, { color: tokens.colors.warning }]}>
            🛠️ Developer QA Bypass Mode
          </Text>
          <View style={styles.debugButtons}>
            {(['admin', 'teacher', 'student', 'parent'] as const).map(role => (
              <TouchableOpacity
                key={role}
                style={[styles.debugButton, { borderColor: tokens.colors.warning }]}
                onPress={() => handleDebugLogin(role)}
              >
                <Text style={[styles.debugButtonText, { color: tokens.colors.warning }]}>
                  QA {role.toUpperCase()}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    justifyContent: 'center',
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    marginBottom: 8,
    textAlign: 'center',
  },
  subtitle: {
    fontSize: 16,
    marginBottom: 32,
    textAlign: 'center',
  },
  inputContainer: {
    marginBottom: 24,
  },
  input: {
    borderWidth: 1,
    borderRadius: 8,
    padding: 16,
    marginBottom: 16,
    fontSize: 16,
  },
  button: {
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
  },
  buttonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  debugContainer: {
    marginTop: 40,
    padding: 16,
    borderWidth: 1,
    borderRadius: 12,
    borderStyle: 'dashed',
    borderColor: '#F59E0B',
  },
  debugTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 12,
  },
  debugButtons: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-around',
  },
  debugButton: {
    borderWidth: 1,
    borderRadius: 8,
    paddingVertical: 8,
    paddingHorizontal: 12,
    margin: 4,
  },
  debugButtonText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
});
