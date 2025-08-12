import React, { useState, useEffect } from 'react';
import {
  View,
  StyleSheet,
  ScrollView,
  Image,
  Alert,
} from 'react-native';
import {
  Text,
  Card,
  Switch,
  Button,
  TextInput,
  Dialog,
  Portal,
  List,
  Chip,
  useTheme,
  ActivityIndicator,
} from 'react-native-paper';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Toast from 'react-native-toast-message';

import { Header } from '@/components/common/Header';
import { api } from '@/services/api';

interface MFAMethod {
  method: string;
  name: string;
  configured: boolean;
  configuredAt?: string;
}

export function MFASettingsScreen() {
  const theme = useTheme();
  const queryClient = useQueryClient();
  const [showSetupDialog, setShowSetupDialog] = useState(false);
  const [selectedMethod, setSelectedMethod] = useState<string>('');
  const [setupData, setSetupData] = useState<any>(null);
  const [verificationCode, setVerificationCode] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');

  // Fetch MFA status
  const { data: mfaStatus, isLoading } = useQuery({
    queryKey: ['mfa-status'],
    queryFn: async () => {
      const response = await api.get('/mfa/status');
      return response.data;
    },
  });

  // Setup MFA method
  const setupMutation = useMutation({
    mutationFn: async (method: string) => {
      const payload: any = { method };
      if (method === 'sms' && phoneNumber) {
        payload.phone_number = phoneNumber;
      }
      
      const response = await api.post(`/mfa/setup/${method}`, payload);
      return response.data;
    },
    onSuccess: (data) => {
      setSetupData(data);
      if (data.method === 'totp') {
        // Show QR code for TOTP
      } else if (data.method === 'sms') {
        Toast.show({
          type: 'success',
          text1: 'Verification Code Sent',
          text2: 'Please check your SMS messages',
        });
      }
    },
    onError: (error: any) => {
      Toast.show({
        type: 'error',
        text1: 'Setup Failed',
        text2: error.response?.data?.detail || 'Failed to setup MFA method',
      });
    },
  });

  // Verify setup
  const verifyMutation = useMutation({
    mutationFn: async () => {
      const response = await api.post('/mfa/verify-setup', {
        code: verificationCode,
        setup_key: setupData?.setup_key,
      });
      return response.data;
    },
    onSuccess: (data) => {
      if (data.backup_codes) {
        // Show backup codes
        Alert.alert(
          'Save Your Backup Codes',
          `Please save these backup codes in a secure location:\n\n${data.backup_codes.join('\n')}`,
          [{ text: 'OK' }]
        );
      }
      
      Toast.show({
        type: 'success',
        text1: 'MFA Enabled',
        text2: 'Two-factor authentication has been set up successfully',
      });
      
      setShowSetupDialog(false);
      setSetupData(null);
      setVerificationCode('');
      queryClient.invalidateQueries({ queryKey: ['mfa-status'] });
    },
    onError: (error: any) => {
      Toast.show({
        type: 'error',
        text1: 'Verification Failed',
        text2: error.response?.data?.detail || 'Invalid verification code',
      });
    },
  });

  // Disable MFA method
  const disableMutation = useMutation({
    mutationFn: async (method: string) => {
      const response = await api.delete(`/mfa/disable/${method}`);
      return response.data;
    },
    onSuccess: () => {
      Toast.show({
        type: 'success',
        text1: 'MFA Method Disabled',
        text2: 'The authentication method has been removed',
      });
      queryClient.invalidateQueries({ queryKey: ['mfa-status'] });
    },
    onError: (error: any) => {
      Toast.show({
        type: 'error',
        text1: 'Failed to Disable',
        text2: error.response?.data?.detail || 'Could not disable method',
      });
    },
  });

  const handleSetupMethod = (method: string) => {
    setSelectedMethod(method);
    setShowSetupDialog(true);
    setupMutation.mutate(method);
  };

  const handleDisableMethod = (method: string) => {
    Alert.alert(
      'Disable Authentication Method',
      'Are you sure you want to disable this authentication method?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Disable',
          style: 'destructive',
          onPress: () => disableMutation.mutate(method),
        },
      ]
    );
  };

  const getMethodIcon = (method: string) => {
    switch (method) {
      case 'totp':
        return 'cellphone-key';
      case 'sms':
        return 'message-text';
      case 'email':
        return 'email';
      case 'backup_codes':
        return 'backup-restore';
      case 'webauthn':
        return 'key-variant';
      default:
        return 'shield-check';
    }
  };

  if (isLoading) {
    return (
      <View style={styles.container}>
        <Header title="Two-Factor Authentication" back />
        <View style={styles.loading}>
          <ActivityIndicator size="large" />
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <Header title="Two-Factor Authentication" back />
      
      <ScrollView showsVerticalScrollIndicator={false}>
        {/* Security Score */}
        <Card style={styles.scoreCard}>
          <Card.Content>
            <View style={styles.scoreHeader}>
              <Icon
                name="shield-check"
                size={48}
                color={theme.colors.primary}
              />
              <View style={styles.scoreInfo}>
                <Text variant="headlineMedium" style={styles.scoreValue}>
                  {mfaStatus?.security_score || 0}%
                </Text>
                <Text variant="bodyMedium" style={styles.scoreLabel}>
                  Security Score
                </Text>
              </View>
            </View>
            
            {mfaStatus?.recommendations?.filter(Boolean).length > 0 && (
              <View style={styles.recommendations}>
                <Text variant="titleSmall" style={styles.recommendTitle}>
                  Recommendations
                </Text>
                {mfaStatus.recommendations.filter(Boolean).map((rec: string, index: number) => (
                  <View key={index} style={styles.recommendation}>
                    <Icon name="information" size={16} color="#6b7280" />
                    <Text variant="bodySmall" style={styles.recommendText}>
                      {rec}
                    </Text>
                  </View>
                ))}
              </View>
            )}
          </Card.Content>
        </Card>

        {/* MFA Status */}
        <Card style={styles.statusCard}>
          <Card.Content>
            <View style={styles.statusHeader}>
              <Text variant="titleMedium" style={styles.sectionTitle}>
                2FA Status
              </Text>
              <Chip
                style={[
                  styles.statusChip,
                  {
                    backgroundColor: mfaStatus?.mfa_enabled
                      ? '#10b98120'
                      : '#ef444420',
                  },
                ]}
                textStyle={[
                  styles.statusText,
                  {
                    color: mfaStatus?.mfa_enabled ? '#10b981' : '#ef4444',
                  },
                ]}
              >
                {mfaStatus?.mfa_enabled ? 'Enabled' : 'Disabled'}
              </Chip>
            </View>
            
            <Text variant="bodySmall" style={styles.statusDescription}>
              {mfaStatus?.mfa_enabled
                ? 'Your account is protected with two-factor authentication'
                : 'Enable two-factor authentication for enhanced security'}
            </Text>
          </Card.Content>
        </Card>

        {/* Available Methods */}
        <Text variant="titleMedium" style={styles.methodsTitle}>
          Authentication Methods
        </Text>

        {mfaStatus?.configured_methods?.map((method: any) => (
          <Card key={method.method} style={styles.methodCard}>
            <List.Item
              title={method.name}
              description={`Configured ${new Date(method.configured_at || '').toLocaleDateString()}`}
              left={(props) => (
                <Icon
                  {...props}
                  name={getMethodIcon(method.method)}
                  size={24}
                  color={theme.colors.primary}
                />
              )}
              right={() => (
                <Button
                  mode="text"
                  onPress={() => handleDisableMethod(method.method)}
                  textColor="#ef4444"
                >
                  Disable
                </Button>
              )}
            />
          </Card>
        ))}

        {/* Add Methods */}
        {mfaStatus?.available_methods?.map((method: string) => {
          const methodConfig = {
            totp: {
              name: 'Authenticator App',
              description: 'Use Google Authenticator, Authy, or similar',
              icon: 'cellphone-key',
            },
            sms: {
              name: 'SMS Text Message',
              description: 'Receive codes via text message',
              icon: 'message-text',
            },
            webauthn: {
              name: 'Security Key',
              description: 'Use a hardware security key',
              icon: 'key-variant',
            },
          }[method];

          if (!methodConfig) return null;

          return (
            <Card key={method} style={styles.methodCard}>
              <List.Item
                title={methodConfig.name}
                description={methodConfig.description}
                left={(props) => (
                  <Icon
                    {...props}
                    name={methodConfig.icon}
                    size={24}
                    color="#6b7280"
                  />
                )}
                right={() => (
                  <Button
                    mode="contained"
                    onPress={() => handleSetupMethod(method)}
                  >
                    Setup
                  </Button>
                )}
              />
            </Card>
          );
        })}
      </ScrollView>

      {/* Setup Dialog */}
      <Portal>
        <Dialog
          visible={showSetupDialog}
          onDismiss={() => {
            setShowSetupDialog(false);
            setSetupData(null);
            setVerificationCode('');
          }}
        >
          <Dialog.Title>
            {selectedMethod === 'totp'
              ? 'Setup Authenticator App'
              : selectedMethod === 'sms'
              ? 'Setup SMS Authentication'
              : 'Setup Authentication'}
          </Dialog.Title>
          
          <Dialog.Content>
            {setupData?.method === 'totp' && setupData?.qr_code && (
              <View style={styles.qrContainer}>
                <Image
                  source={{ uri: setupData.qr_code }}
                  style={styles.qrCode}
                />
                <Text variant="bodySmall" style={styles.qrInstructions}>
                  Scan this QR code with your authenticator app
                </Text>
                <Text variant="bodySmall" style={styles.manualEntry}>
                  Manual entry: {setupData.secret}
                </Text>
              </View>
            )}
            
            {selectedMethod === 'sms' && !setupData && (
              <TextInput
                label="Phone Number"
                value={phoneNumber}
                onChangeText={setPhoneNumber}
                placeholder="+1234567890"
                keyboardType="phone-pad"
                style={styles.input}
              />
            )}
            
            {setupData && (
              <TextInput
                label="Verification Code"
                value={verificationCode}
                onChangeText={setVerificationCode}
                placeholder="Enter 6-digit code"
                keyboardType="number-pad"
                maxLength={6}
                style={styles.input}
              />
            )}
          </Dialog.Content>
          
          <Dialog.Actions>
            <Button
              onPress={() => {
                setShowSetupDialog(false);
                setSetupData(null);
                setVerificationCode('');
              }}
            >
              Cancel
            </Button>
            {setupData && (
              <Button
                onPress={() => verifyMutation.mutate()}
                disabled={verificationCode.length !== 6}
              >
                Verify
              </Button>
            )}
          </Dialog.Actions>
        </Dialog>
      </Portal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  loading: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  scoreCard: {
    margin: 16,
  },
  scoreHeader: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  scoreInfo: {
    marginLeft: 16,
  },
  scoreValue: {
    fontWeight: 'bold',
    color: '#1f2937',
  },
  scoreLabel: {
    color: '#6b7280',
  },
  recommendations: {
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#e5e7eb',
  },
  recommendTitle: {
    marginBottom: 8,
    color: '#374151',
  },
  recommendation: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginTop: 6,
  },
  recommendText: {
    marginLeft: 8,
    flex: 1,
    color: '#6b7280',
  },
  statusCard: {
    marginHorizontal: 16,
    marginBottom: 16,
  },
  statusHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  sectionTitle: {
    fontWeight: '600',
    color: '#1f2937',
  },
  statusChip: {
    height: 24,
  },
  statusText: {
    fontSize: 12,
    fontWeight: '600',
  },
  statusDescription: {
    color: '#6b7280',
  },
  methodsTitle: {
    marginHorizontal: 16,
    marginBottom: 12,
    fontWeight: '600',
    color: '#1f2937',
  },
  methodCard: {
    marginHorizontal: 16,
    marginBottom: 12,
  },
  qrContainer: {
    alignItems: 'center',
    marginVertical: 16,
  },
  qrCode: {
    width: 200,
    height: 200,
    marginBottom: 16,
  },
  qrInstructions: {
    textAlign: 'center',
    color: '#6b7280',
    marginBottom: 8,
  },
  manualEntry: {
    textAlign: 'center',
    color: '#374151',
    fontFamily: 'monospace',
  },
  input: {
    marginVertical: 8,
  },
});