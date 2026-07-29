import * as LocalAuthentication from 'expo-local-authentication';

export async function isBiometricSupported(): Promise<boolean> {
  try {
    const hasHardware = await LocalAuthentication.hasHardwareAsync();
    const isEnrolled = await LocalAuthentication.isEnrolledAsync();
    return hasHardware && isEnrolled;
  } catch (error) {
    return false;
  }
}

export async function authenticateWithBiometrics(reason: string = 'Scan your biometric credential to login'): Promise<boolean> {
  try {
    const supported = await isBiometricSupported();
    if (!supported) return false;

    const result = await LocalAuthentication.authenticateAsync({
      promptMessage: reason,
      fallbackLabel: 'Enter Password',
      disableDeviceFallback: false,
    });
    
    return result.success;
  } catch (error) {
    return false;
  }
}
