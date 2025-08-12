import React from 'react';
import { View, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { Text, useTheme } from 'react-native-paper';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { useNavigation } from '@react-navigation/native';

interface QuickActionItem {
  id: string;
  title: string;
  icon: string;
  color: string;
  route: string;
}

const actions: QuickActionItem[] = [
  {
    id: '1',
    title: 'Create Campaign',
    icon: 'plus-circle',
    color: '#6366f1',
    route: 'CreateCampaign',
  },
  {
    id: '2',
    title: 'AI Content',
    icon: 'robot',
    color: '#10b981',
    route: 'AIContentGenerator',
  },
  {
    id: '3',
    title: 'Analytics',
    icon: 'chart-line',
    color: '#f59e0b',
    route: 'Analytics',
  },
  {
    id: '4',
    title: 'Optimize',
    icon: 'rocket',
    color: '#ef4444',
    route: 'AIOptimization',
  },
];

export function QuickActions() {
  const theme = useTheme();
  const navigation = useNavigation();

  const handlePress = (route: string) => {
    navigation.navigate(route as never);
  };

  return (
    <View style={styles.container}>
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
      >
        {actions.map((action) => (
          <TouchableOpacity
            key={action.id}
            style={styles.actionItem}
            onPress={() => handlePress(action.route)}
            activeOpacity={0.7}
          >
            <View
              style={[
                styles.iconContainer,
                { backgroundColor: `${action.color}20` },
              ]}
            >
              <Icon name={action.icon} size={28} color={action.color} />
            </View>
            <Text variant="bodySmall" style={styles.actionText}>
              {action.title}
            </Text>
          </TouchableOpacity>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginVertical: 16,
  },
  scrollContent: {
    paddingHorizontal: 16,
  },
  actionItem: {
    alignItems: 'center',
    marginHorizontal: 12,
  },
  iconContainer: {
    width: 64,
    height: 64,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 8,
  },
  actionText: {
    color: '#4b5563',
    textAlign: 'center',
  },
});