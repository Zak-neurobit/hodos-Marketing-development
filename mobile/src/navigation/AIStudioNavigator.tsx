import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from 'react-native-paper';

// AI Studio Screens
import { AIStudioHomeScreen } from '@/screens/ai/AIStudioHomeScreen';
import { AIContentGeneratorScreen } from '@/screens/ai/AIContentGeneratorScreen';
import { AIImageGeneratorScreen } from '@/screens/ai/AIImageGeneratorScreen';
import { AIVideoGeneratorScreen } from '@/screens/ai/AIVideoGeneratorScreen';
import { AIAgentsScreen } from '@/screens/ai/AIAgentsScreen';
import { AIOptimizationScreen } from '@/screens/ai/AIOptimizationScreen';

export type AIStudioStackParamList = {
  AIStudioHome: undefined;
  AIContentGenerator: undefined;
  AIImageGenerator: undefined;
  AIVideoGenerator: undefined;
  AIAgents: undefined;
  AIOptimization: { campaignId?: string };
};

const Stack = createNativeStackNavigator<AIStudioStackParamList>();

export function AIStudioNavigator() {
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
        name="AIStudioHome"
        component={AIStudioHomeScreen}
        options={{
          title: 'AI Studio',
          headerShown: true,
        }}
      />
      <Stack.Screen
        name="AIContentGenerator"
        component={AIContentGeneratorScreen}
        options={{
          title: 'Content Generator',
        }}
      />
      <Stack.Screen
        name="AIImageGenerator"
        component={AIImageGeneratorScreen}
        options={{
          title: 'Image Generator',
        }}
      />
      <Stack.Screen
        name="AIVideoGenerator"
        component={AIVideoGeneratorScreen}
        options={{
          title: 'Video Generator',
        }}
      />
      <Stack.Screen
        name="AIAgents"
        component={AIAgentsScreen}
        options={{
          title: 'AI Agents',
        }}
      />
      <Stack.Screen
        name="AIOptimization"
        component={AIOptimizationScreen}
        options={{
          title: 'AI Optimization',
        }}
      />
    </Stack.Navigator>
  );
}