import React from 'react';
import { View, StyleSheet } from 'react-native';
import { Card, Text, Button, useTheme } from 'react-native-paper';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import LottieView from 'lottie-react-native';

interface Insight {
  id: string;
  type: 'optimization' | 'warning' | 'opportunity' | 'achievement';
  title: string;
  description: string;
  action?: {
    label: string;
    onPress: () => void;
  };
}

interface AIInsightsProps {
  insights?: Insight[];
}

export function AIInsights({ insights = [] }: AIInsightsProps) {
  const theme = useTheme();

  const getInsightIcon = (type: string) => {
    switch (type) {
      case 'optimization':
        return { name: 'rocket', color: '#6366f1' };
      case 'warning':
        return { name: 'alert-circle', color: '#f59e0b' };
      case 'opportunity':
        return { name: 'lightbulb', color: '#10b981' };
      case 'achievement':
        return { name: 'trophy', color: '#8b5cf6' };
      default:
        return { name: 'information', color: '#6b7280' };
    }
  };

  if (insights.length === 0) {
    return null;
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <View style={styles.titleContainer}>
          <Icon name="robot" size={24} color={theme.colors.primary} />
          <Text variant="titleMedium" style={styles.title}>
            AI Insights
          </Text>
        </View>
        <Text variant="bodySmall" style={styles.powered}>
          Powered by CrewAI
        </Text>
      </View>

      {insights.map((insight) => {
        const icon = getInsightIcon(insight.type);
        
        return (
          <Card key={insight.id} style={styles.insightCard}>
            <Card.Content>
              <View style={styles.insightHeader}>
                <View
                  style={[
                    styles.iconContainer,
                    { backgroundColor: `${icon.color}20` },
                  ]}
                >
                  <Icon name={icon.name} size={20} color={icon.color} />
                </View>
                <View style={styles.insightContent}>
                  <Text variant="titleSmall" style={styles.insightTitle}>
                    {insight.title}
                  </Text>
                  <Text variant="bodySmall" style={styles.insightDescription}>
                    {insight.description}
                  </Text>
                  {insight.action && (
                    <Button
                      mode="text"
                      onPress={insight.action.onPress}
                      style={styles.actionButton}
                      labelStyle={styles.actionLabel}
                      compact
                    >
                      {insight.action.label}
                    </Button>
                  )}
                </View>
              </View>
            </Card.Content>
          </Card>
        );
      })}

      <Card style={styles.aiCard}>
        <Card.Content style={styles.aiContent}>
          <View style={styles.aiAnimation}>
            <Icon name="brain" size={48} color={theme.colors.primary} />
          </View>
          <View style={styles.aiTextContainer}>
            <Text variant="titleSmall" style={styles.aiTitle}>
              AI is analyzing your campaigns
            </Text>
            <Text variant="bodySmall" style={styles.aiSubtitle}>
              New insights will appear here as we learn more about your performance
            </Text>
          </View>
        </Card.Content>
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingHorizontal: 16,
    marginTop: 16,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  titleContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  title: {
    fontWeight: '600',
    color: '#1f2937',
    marginLeft: 8,
  },
  powered: {
    color: '#9ca3af',
    fontStyle: 'italic',
  },
  insightCard: {
    marginBottom: 12,
  },
  insightHeader: {
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  iconContainer: {
    width: 36,
    height: 36,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 12,
  },
  insightContent: {
    flex: 1,
  },
  insightTitle: {
    fontWeight: '600',
    color: '#1f2937',
    marginBottom: 4,
  },
  insightDescription: {
    color: '#4b5563',
    lineHeight: 18,
  },
  actionButton: {
    alignSelf: 'flex-start',
    marginTop: 8,
    marginLeft: -8,
  },
  actionLabel: {
    fontSize: 13,
  },
  aiCard: {
    marginTop: 8,
    backgroundColor: '#f3f4f6',
  },
  aiContent: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 20,
  },
  aiAnimation: {
    marginRight: 16,
  },
  aiTextContainer: {
    flex: 1,
  },
  aiTitle: {
    color: '#374151',
    marginBottom: 4,
  },
  aiSubtitle: {
    color: '#6b7280',
    lineHeight: 18,
  },
});