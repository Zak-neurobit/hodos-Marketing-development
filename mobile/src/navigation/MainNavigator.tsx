import React from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { useTheme } from 'react-native-paper';

// Tab Screens
import { DashboardScreen } from '@/screens/dashboard/DashboardScreen';
import { CampaignsNavigator } from './CampaignsNavigator';
import { AIStudioNavigator } from './AIStudioNavigator';
import { AnalyticsNavigator } from './AnalyticsNavigator';
import { SettingsNavigator } from './SettingsNavigator';

export type MainTabParamList = {
  Dashboard: undefined;
  Campaigns: undefined;
  AIStudio: undefined;
  Analytics: undefined;
  Settings: undefined;
};

const Tab = createBottomTabNavigator<MainTabParamList>();

export function MainNavigator() {
  const theme = useTheme();

  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        tabBarIcon: ({ focused, color, size }) => {
          let iconName = 'home';

          switch (route.name) {
            case 'Dashboard':
              iconName = 'view-dashboard';
              break;
            case 'Campaigns':
              iconName = 'bullhorn';
              break;
            case 'AIStudio':
              iconName = 'robot';
              break;
            case 'Analytics':
              iconName = 'chart-line';
              break;
            case 'Settings':
              iconName = 'cog';
              break;
          }

          return <Icon name={iconName} size={size} color={color} />;
        },
        tabBarActiveTintColor: theme.colors.primary,
        tabBarInactiveTintColor: '#999',
        tabBarStyle: {
          backgroundColor: theme.colors.surface,
          borderTopWidth: 0,
          elevation: 8,
          shadowOpacity: 0.1,
          shadowRadius: 4,
        },
        headerShown: false,
      })}
    >
      <Tab.Screen
        name="Dashboard"
        component={DashboardScreen}
        options={{ title: 'Home' }}
      />
      <Tab.Screen
        name="Campaigns"
        component={CampaignsNavigator}
        options={{ title: 'Campaigns' }}
      />
      <Tab.Screen
        name="AIStudio"
        component={AIStudioNavigator}
        options={{ title: 'AI Studio' }}
      />
      <Tab.Screen
        name="Analytics"
        component={AnalyticsNavigator}
        options={{ title: 'Analytics' }}
      />
      <Tab.Screen
        name="Settings"
        component={SettingsNavigator}
        options={{ title: 'Settings' }}
      />
    </Tab.Navigator>
  );
}