import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from 'react-native-paper';

// Settings Screens
import { SettingsHomeScreen } from '@/screens/settings/SettingsHomeScreen';
import { ProfileScreen } from '@/screens/settings/ProfileScreen';
import { SecurityScreen } from '@/screens/settings/SecurityScreen';
import { MFASettingsScreen } from '@/screens/settings/MFASettingsScreen';
import { IntegrationsScreen } from '@/screens/settings/IntegrationsScreen';
import { NotificationsScreen } from '@/screens/settings/NotificationsScreen';
import { BillingScreen } from '@/screens/settings/BillingScreen';
import { WorkspaceScreen } from '@/screens/settings/WorkspaceScreen';
import { AboutScreen } from '@/screens/settings/AboutScreen';

export type SettingsStackParamList = {
  SettingsHome: undefined;
  Profile: undefined;
  Security: undefined;
  MFASettings: undefined;
  Integrations: undefined;
  Notifications: undefined;
  Billing: undefined;
  Workspace: undefined;
  About: undefined;
};

const Stack = createNativeStackNavigator<SettingsStackParamList>();

export function SettingsNavigator() {
  const theme = useTheme();

  return (
    <Stack.Navigator
      screenOptions={{
        headerStyle: {
          backgroundColor: theme.colors.primary,
        },
        headerTintColor: '#fff',
        headerTitleStyle: {
          fontWeight: '600',
        },
      }}
    >
      <Stack.Screen
        name="SettingsHome"
        component={SettingsHomeScreen}
        options={{
          title: 'Settings',
          headerShown: true,
        }}
      />
      <Stack.Screen
        name="Profile"
        component={ProfileScreen}
        options={{
          title: 'Profile',
        }}
      />
      <Stack.Screen
        name="Security"
        component={SecurityScreen}
        options={{
          title: 'Security',
        }}
      />
      <Stack.Screen
        name="MFASettings"
        component={MFASettingsScreen}
        options={{
          title: 'Two-Factor Authentication',
        }}
      />
      <Stack.Screen
        name="Integrations"
        component={IntegrationsScreen}
        options={{
          title: 'Integrations',
        }}
      />
      <Stack.Screen
        name="Notifications"
        component={NotificationsScreen}
        options={{
          title: 'Notifications',
        }}
      />
      <Stack.Screen
        name="Billing"
        component={BillingScreen}
        options={{
          title: 'Billing & Usage',
        }}
      />
      <Stack.Screen
        name="Workspace"
        component={WorkspaceScreen}
        options={{
          title: 'Workspace',
        }}
      />
      <Stack.Screen
        name="About"
        component={AboutScreen}
        options={{
          title: 'About',
        }}
      />
    </Stack.Navigator>
  );
}