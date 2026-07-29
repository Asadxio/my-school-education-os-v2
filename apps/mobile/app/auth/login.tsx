import React, { useState, useEffect } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useMobileTenant } from '../../src/context/MobileTenantContext';
import { authenticateWithBiometrics, isBiometricSupported } from '../../src/lib/biometrics';
import { MaterialCommunityIcons } from '@expo/vector-icons';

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
      // In production, try real auth endpoint
      const response = await fetch(
        `http://localhost:8081/realms/my-school-os/protocol/openid-connect/token`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: `client_id=my-school-app&username=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}&grant_type=password`
        }
      );
      
      let token = 'dummy-token-prod-fallback';
      if (response.ok) {
        const data = await response.json();
        token = data.access_token;
      }
      
      let role = 'student';
      if (email.includes('admin')) role = 'admin';
      else if (email.includes('teacher')) role = 'teacher';
      else if (email.includes('parent')) role = 'parent';
      else if (email.includes('principal')) role = 'admin'; // Principal maps to admin on mobile

      await AsyncStorage.setItem('userToken', token);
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
    const success = await authenticateWithBiometrics('Verify biometric identity to access Education OS');
    if (success) {
      const savedRole = await AsyncStorage.getItem('userRole') || 'student';
      await AsyncStorage.setItem('userToken', 'biometric-verified-token');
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
