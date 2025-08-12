import React from 'react';
import { View, StyleSheet } from 'react-native';
import { Card, Text, useTheme } from 'react-native-paper';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';

interface MetricCardProps {
  title: string;
  value: string | number;
  change: number;
  icon: string;
  color: string;
}

export function MetricCard({ title, value, change, icon, color }: MetricCardProps) {
  const theme = useTheme();
  const isPositive = change >= 0;

  return (
    <Card style={styles.card}>
      <Card.Content style={styles.content}>
        <View style={[styles.iconContainer, { backgroundColor: `${color}20` }]}>
          <Icon name={icon} size={24} color={color} />
        </View>
        
        <View style={styles.textContainer}>
          <Text variant="bodyMedium" style={styles.title}>
            {title}
          </Text>
          <Text variant="headlineSmall" style={styles.value}>
            {value}
          </Text>
          <View style={styles.changeContainer}>
            <Icon
              name={isPositive ? 'trending-up' : 'trending-down'}
              size={16}
              color={isPositive ? '#10b981' : '#ef4444'}
            />
            <Text
              variant="bodySmall"
              style={[
                styles.change,
                { color: isPositive ? '#10b981' : '#ef4444' },
              ]}
            >
              {Math.abs(change)}%
            </Text>
          </View>
        </View>
      </Card.Content>
    </Card>
  );
}

const styles = StyleSheet.create({
  card: {
    flex: 1,
    margin: 8,
    minWidth: '45%',
  },
  content: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  iconContainer: {
    width: 48,
    height: 48,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 12,
  },
  textContainer: {
    flex: 1,
  },
  title: {
    color: '#6b7280',
    marginBottom: 4,
  },
  value: {
    fontWeight: 'bold',
    color: '#1f2937',
  },
  changeContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 4,
  },
  change: {
    marginLeft: 4,
    fontWeight: '600',
  },
});