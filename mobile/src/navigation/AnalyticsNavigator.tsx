import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from 'react-native-paper';

// Analytics Screens
import { AnalyticsDashboardScreen } from '@/screens/analytics/AnalyticsDashboardScreen';
import { PlatformAnalyticsScreen } from '@/screens/analytics/PlatformAnalyticsScreen';
import { ConversionAnalyticsScreen } from '@/screens/analytics/ConversionAnalyticsScreen';
import { AudienceAnalyticsScreen } from '@/screens/analytics/AudienceAnalyticsScreen';
import { ReportsScreen } from '@/screens/analytics/ReportsScreen';
import { PredictiveAnalyticsScreen } from '@/screens/analytics/PredictiveAnalyticsScreen';

export type AnalyticsStackParamList = {
  AnalyticsDashboard: undefined;
  PlatformAnalytics: { platform?: string };
  ConversionAnalytics: undefined;
  AudienceAnalytics: undefined;
  Reports: undefined;
  PredictiveAnalytics: undefined;
};

const Stack = createNativeStackNavigator<AnalyticsStackParamList>();

export function AnalyticsNavigator() {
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
        name="AnalyticsDashboard"
        component={AnalyticsDashboardScreen}
        options={{
          title: 'Analytics',
          headerShown: true,
        }}
      />
      <Stack.Screen
        name="PlatformAnalytics"
        component={PlatformAnalyticsScreen}
        options={{
          title: 'Platform Analytics',
        }}
      />
      <Stack.Screen
        name="ConversionAnalytics"
        component={ConversionAnalyticsScreen}
        options={{
          title: 'Conversions',
        }}
      />
      <Stack.Screen
        name="AudienceAnalytics"
        component={AudienceAnalyticsScreen}
        options={{
          title: 'Audience Insights',
        }}
      />
      <Stack.Screen
        name="Reports"
        component={ReportsScreen}
        options={{
          title: 'Reports',
        }}
      />
      <Stack.Screen
        name="PredictiveAnalytics"
        component={PredictiveAnalyticsScreen}
        options={{
          title: 'Predictive Analytics',
        }}
      />
    </Stack.Navigator>
  );
}