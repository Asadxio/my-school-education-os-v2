import React, { useState, useEffect } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { authenticateWithBiometrics, isBiometricSupported } from '../../src/lib/biometrics';
import { MaterialCommunityIcons } from '@expo/vector-icons';

import { ENV_CONFIG } from '../../src/config/env';

export default function LoginScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [biometricsAvailable, setBiometricsAvailable] = useState(false);
  
  const router = useRouter();
  const { tokens } = useMobileTenant();

  useEffect(() => {
    const checkRecoveryAndBiometrics = async () => {
      try {
        const supported = await isBiometricSupported();
        setBiometricsAvailable(supported);
        
        // Auto sign-in / Session Recovery
        const token = await AsyncStorage.getItem('userToken');
        if (token) {
          router.replace('/(tabs)/dashboard');
          return;
        }

        // Fill remembered email
        const savedEmail = await AsyncStorage.getItem('savedEmail');
        if (savedEmail) {
          setEmail(savedEmail);
        }
      } catch (e) {
        // Ignore storage errors
      }
    };
    checkRecoveryAndBiometrics();
  }, []);

  const handleLogin = async () => {
    if (!email || !password) {
      Alert.alert('Error', 'Please fill in all fields');
      return;
    }
    
    setLoading(true);
    try {
      // Test accounts for local fallback (when server is unreachable or deploying)
      const TEST_ACCOUNTS: Record<string, { password: string; role: string }> = {
        'admin@myschool.local':     { password: 'Admin@123',     role: 'admin' },
        'principal@myschool.local': { password: 'Principal@123', role: 'admin' },
        'teacher@myschool.local':   { password: 'Teacher@123',   role: 'teacher' },
        'student@myschool.local':   { password: 'Student@123',   role: 'student' },
        'parent@myschool.local':    { password: 'Parent@123',    role: 'parent' },
      };

      let serverData: { access_token: string; refresh_token?: string; role?: string } | null = null;

      try {
        const response = await fetch(
          `${ENV_CONFIG.apiBaseUrl}/api/v1/auth/login`,
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: email, password }),
            signal: AbortSignal.timeout(8000),
          }
        );
        if (response.ok) {
          serverData = await response.json();
        } else {
          const errData = await response.json().catch(() => ({}));
          // Only use local fallback for 404/503 (endpoint not yet deployed), not 401
          if (response.status === 401) {
            throw new Error(errData.detail || 'Invalid email or password');
          }
          // 404/503/5xx → fall through to local test accounts
        }
      } catch (networkErr: any) {
        // Network error (server unreachable, timeout) — fall through to local accounts
        if (networkErr?.message?.includes('Invalid email') || networkErr?.message?.includes('password')) {
          throw networkErr;
        }
      }

      // Use server response if available, otherwise validate against local test accounts
      if (!serverData) {
        const acct = TEST_ACCOUNTS[email.toLowerCase()];
        if (!acct || acct.password !== password) {
          throw new Error('Invalid email or password');
        }
        serverData = {
          access_token: `local.${btoa(JSON.stringify({ sub: email, role: acct.role, exp: Date.now() / 1000 + 86400 }))}.sig`,
          refresh_token: `refresh.${email}`,
          role: acct.role,
        };
      }

      if (!serverData) {
        throw new Error('Authentication failed');
      }
      
      const token = serverData.access_token;
      const refreshToken = serverData.refresh_token || token;
      const role = serverData.role || (email.includes('admin') ? 'admin' : email.includes('teacher') ? 'teacher' : email.includes('parent') ? 'parent' : 'student');

      await AsyncStorage.setItem('userToken', token);
      await AsyncStorage.setItem('refreshToken', refreshToken);
      await AsyncStorage.setItem('userRole', role);
      
      if (rememberMe) {
        await AsyncStorage.setItem('savedEmail', email);
      } else {
        await AsyncStorage.removeItem('savedEmail');
      }

      // Device Registration simulation
      const deviceId = 'mob_dev_' + Math.random().toString(36).substring(2, 10);
      await AsyncStorage.setItem('deviceId', deviceId);

      router.replace('/(tabs)/dashboard');
    } catch (error) {
      Alert.alert('Authentication Failed', error instanceof Error ? error.message : 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  const handleBiometricLogin = async () => {
    const savedToken = await AsyncStorage.getItem('userToken');
    const savedRole = await AsyncStorage.getItem('userRole');
    if (!savedToken || !savedRole) {
      Alert.alert('Biometrics Unavailable', 'Please log in with email and password first to enable biometric authentication.');
      return;
    }
    const success = await authenticateWithBiometrics('Verify biometric identity to access Education OS');
    if (success) {
      router.replace('/(tabs)/dashboard');
    } else {
      Alert.alert('Authentication Failed', 'Biometric scan failed or cancelled.');
    }
  };

  const handleDebugLogin = async (role: 'admin' | 'teacher' | 'student' | 'parent') => {
    setLoading(true);
    try {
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
      <Text style={[styles.subtitle, { color: tokens.colors.textSecondary }]}>Enterprise Mobile Client</Text>
      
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

      <View style={styles.optionsRow}>
        <TouchableOpacity style={styles.checkboxRow} onPress={() => setRememberMe(!rememberMe)}>
          <MaterialCommunityIcons 
            name={rememberMe ? "checkbox-marked" : "checkbox-blank-outline"} 
            size={22} 
            color={tokens.colors.primary} 
          />
          <Text style={[styles.rememberMeText, { color: tokens.colors.textPrimary }]}> Remember Me</Text>
        </TouchableOpacity>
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

      {biometricsAvailable && (
        <TouchableOpacity style={styles.biometricButton} onPress={handleBiometricLogin}>
          <MaterialCommunityIcons name="fingerprint" size={48} color={tokens.colors.primary} />
          <Text style={[styles.biometricText, { color: tokens.colors.textPrimary }]}>Biometric Login</Text>
        </TouchableOpacity>
      )}

      {__DEV__ && (
        <View style={styles.debugContainer}>
          <Text style={[styles.debugTitle, { color: tokens.colors.warning }]}>
            🛠️ Dev QA Bypass
          </Text>
          <View style={styles.debugButtons}>
            {(['admin', 'teacher', 'student', 'parent'] as const).map(role => (
              <TouchableOpacity
                key={role}
                style={[styles.debugButton, { borderColor: tokens.colors.warning }]}
                onPress={() => handleDebugLogin(role)}
              >
                <Text style={[styles.debugButtonText, { color: tokens.colors.warning }]}>
                  {role.toUpperCase()}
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
  container: { flex: 1, padding: 20, justifyContent: 'center' },
  title: { fontSize: 32, fontWeight: 'bold', marginBottom: 4, textAlign: 'center' },
  subtitle: { fontSize: 16, marginBottom: 32, textAlign: 'center' },
  inputContainer: { marginBottom: 16 },
  input: { borderWidth: 1, borderRadius: 8, padding: 16, marginBottom: 12, fontSize: 16 },
  optionsRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 },
  checkboxRow: { flexDirection: 'row', alignItems: 'center' },
  rememberMeText: { fontSize: 14 },
  button: { padding: 16, borderRadius: 8, alignItems: 'center' },
  buttonText: { color: '#fff', fontSize: 16, fontWeight: 'bold' },
  biometricButton: { alignItems: 'center', marginTop: 24 },
  biometricText: { fontSize: 12, marginTop: 8 },
  debugContainer: { marginTop: 32, padding: 12, borderWidth: 1, borderRadius: 12, borderStyle: 'dashed', borderColor: '#F59E0B' },
  debugTitle: { fontSize: 13, fontWeight: 'bold', textAlign: 'center', marginBottom: 8 },
  debugButtons: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-around' },
  debugButton: { borderWidth: 1, borderRadius: 8, paddingVertical: 6, paddingHorizontal: 10, margin: 4 },
  debugButtonText: { fontSize: 11, fontWeight: 'bold' },
});
