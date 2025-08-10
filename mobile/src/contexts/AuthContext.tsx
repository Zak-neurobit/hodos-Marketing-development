import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Keychain from 'react-native-keychain';

import { authService } from '@/services/auth';
import { apiClient } from '@/services/api';
import { User } from '@/types/user';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signInWithGoogle: () => Promise<void>;
  signInWithMicrosoft: () => Promise<void>;
  signUp: (email: string, password: string, fullName: string) => Promise<void>;
  signOut: () => Promise<void>;
  updateUser: (user: Partial<User>) => void;
  checkBiometrics: () => Promise<boolean>;
  enableBiometrics: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    checkAuthState();
  }, []);

  const checkAuthState = async () => {
    try {
      const token = await AsyncStorage.getItem('@hodos_access_token');
      if (token) {
        // Verify token and get user data
        const userData = await authService.getCurrentUser();
        setUser(userData);
      }
    } catch (error) {
      console.error('Error checking auth state:', error);
      await apiClient.clearTokens();
    } finally {
      setIsLoading(false);
    }
  };

  const signIn = async (email: string, password: string) => {
    const response = await authService.login(email, password);
    const { access_token, refresh_token, user: userData } = response;

    await apiClient.setTokens(access_token, refresh_token);
    setUser(userData);

    // Store credentials in keychain for biometric auth
    await Keychain.setInternetCredentials(
      'hodos.ai',
      email,
      password
    );
  };

  const signInWithGoogle = async () => {
    const response = await authService.loginWithGoogle();
    const { access_token, refresh_token, user: userData } = response;

    await apiClient.setTokens(access_token, refresh_token);
    setUser(userData);
  };

  const signInWithMicrosoft = async () => {
    const response = await authService.loginWithMicrosoft();
    const { access_token, refresh_token, user: userData } = response;

    await apiClient.setTokens(access_token, refresh_token);
    setUser(userData);
  };

  const signUp = async (email: string, password: string, fullName: string) => {
    const response = await authService.register(email, password, fullName);
    const { access_token, refresh_token, user: userData } = response;

    await apiClient.setTokens(access_token, refresh_token);
    setUser(userData);
  };

  const signOut = async () => {
    try {
      await authService.logout();
    } catch (error) {
      console.error('Error during logout:', error);
    } finally {
      await apiClient.clearTokens();
      await Keychain.resetInternetCredentials('hodos.ai');
      setUser(null);
    }
  };

  const updateUser = (updates: Partial<User>) => {
    if (user) {
      setUser({ ...user, ...updates });
    }
  };

  const checkBiometrics = async (): Promise<boolean> => {
    try {
      const biometryType = await Keychain.getSupportedBiometryType();
      return biometryType !== null;
    } catch (error) {
      console.error('Error checking biometrics:', error);
      return false;
    }
  };

  const enableBiometrics = async () => {
    const credentials = await Keychain.getInternetCredentials('hodos.ai');
    if (credentials) {
      await AsyncStorage.setItem('@hodos_biometrics_enabled', 'true');
    } else {
      throw new Error('No credentials stored');
    }
  };

  const value: AuthContextType = {
    user,
    isAuthenticated: !!user,
    isLoading,
    signIn,
    signInWithGoogle,
    signInWithMicrosoft,
    signUp,
    signOut,
    updateUser,
    checkBiometrics,
    enableBiometrics,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}