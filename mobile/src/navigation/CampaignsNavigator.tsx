import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from 'react-native-paper';

// Campaign Screens
import { CampaignsListScreen } from '@/screens/campaigns/CampaignsListScreen';
import { CampaignDetailScreen } from '@/screens/campaigns/CampaignDetailScreen';
import { CreateCampaignScreen } from '@/screens/campaigns/CreateCampaignScreen';
import { EditCampaignScreen } from '@/screens/campaigns/EditCampaignScreen';
import { CampaignAnalyticsScreen } from '@/screens/campaigns/CampaignAnalyticsScreen';

export type CampaignsStackParamList = {
  CampaignsList: undefined;
  CampaignDetail: { campaignId: string };
  CreateCampaign: undefined;
  EditCampaign: { campaignId: string };
  CampaignAnalytics: { campaignId: string };
};

const Stack = createNativeStackNavigator<CampaignsStackParamList>();

export function CampaignsNavigator() {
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
        name="CampaignsList"
        component={CampaignsListScreen}
        options={{
          title: 'Campaigns',
          headerShown: true,
        }}
      />
      <Stack.Screen
        name="CampaignDetail"
        component={CampaignDetailScreen}
        options={{
          title: 'Campaign Details',
        }}
      />
      <Stack.Screen
        name="CreateCampaign"
        component={CreateCampaignScreen}
        options={{
          title: 'Create Campaign',
          presentation: 'modal',
        }}
      />
      <Stack.Screen
        name="EditCampaign"
        component={EditCampaignScreen}
        options={{
          title: 'Edit Campaign',
        }}
      />
      <Stack.Screen
        name="CampaignAnalytics"
        component={CampaignAnalyticsScreen}
        options={{
          title: 'Campaign Analytics',
        }}
      />
    </Stack.Navigator>
  );
}