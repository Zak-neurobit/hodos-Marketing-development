import React from 'react';
import { View, StyleSheet, TouchableOpacity } from 'react-native';
import { Card, Text, Chip, useTheme, Button } from 'react-native-paper';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { useNavigation } from '@react-navigation/native';

interface Campaign {
  id: string;
  name: string;
  status: 'active' | 'paused' | 'draft' | 'completed';
  platforms: string[];
  spend: number;
  impressions: number;
  clicks: number;
}

interface RecentCampaignsProps {
  campaigns?: Campaign[];
}

export function RecentCampaigns({ campaigns = [] }: RecentCampaignsProps) {
  const theme = useTheme();
  const navigation = useNavigation();

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return '#10b981';
      case 'paused':
        return '#f59e0b';
      case 'draft':
        return '#6b7280';
      case 'completed':
        return '#6366f1';
      default:
        return '#6b7280';
    }
  };

  const formatNumber = (num: number) => {
    if (num >= 1000000) {
      return `${(num / 1000000).toFixed(1)}M`;
    } else if (num >= 1000) {
      return `${(num / 1000).toFixed(1)}K`;
    }
    return num.toString();
  };

  if (campaigns.length === 0) {
    return (
      <Card style={styles.emptyCard}>
        <Card.Content style={styles.emptyContent}>
          <Icon name="bullhorn-outline" size={48} color="#9ca3af" />
          <Text variant="bodyLarge" style={styles.emptyText}>
            No campaigns yet
          </Text>
          <Button
            mode="contained"
            onPress={() => navigation.navigate('CreateCampaign' as never)}
            style={styles.createButton}
          >
            Create Your First Campaign
          </Button>
        </Card.Content>
      </Card>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text variant="titleMedium" style={styles.title}>
          Recent Campaigns
        </Text>
        <Button
          mode="text"
          onPress={() => navigation.navigate('Campaigns' as never)}
          compact
        >
          View All
        </Button>
      </View>

      {campaigns.slice(0, 3).map((campaign) => (
        <TouchableOpacity
          key={campaign.id}
          onPress={() =>
            navigation.navigate('CampaignDetail' as never, {
              campaignId: campaign.id,
            } as never)
          }
        >
          <Card style={styles.campaignCard}>
            <Card.Content>
              <View style={styles.campaignHeader}>
                <View style={styles.campaignInfo}>
                  <Text variant="titleMedium" style={styles.campaignName}>
                    {campaign.name}
                  </Text>
                  <View style={styles.platforms}>
                    {campaign.platforms.map((platform) => (
                      <Chip
                        key={platform}
                        compact
                        style={styles.platformChip}
                        textStyle={styles.platformText}
                      >
                        {platform}
                      </Chip>
                    ))}
                  </View>
                </View>
                <Chip
                  style={[
                    styles.statusChip,
                    { backgroundColor: `${getStatusColor(campaign.status)}20` },
                  ]}
                  textStyle={[
                    styles.statusText,
                    { color: getStatusColor(campaign.status) },
                  ]}
                >
                  {campaign.status}
                </Chip>
              </View>

              <View style={styles.metrics}>
                <View style={styles.metric}>
                  <Text variant="bodySmall" style={styles.metricLabel}>
                    Spend
                  </Text>
                  <Text variant="titleSmall" style={styles.metricValue}>
                    ${campaign.spend}
                  </Text>
                </View>
                <View style={styles.metric}>
                  <Text variant="bodySmall" style={styles.metricLabel}>
                    Impressions
                  </Text>
                  <Text variant="titleSmall" style={styles.metricValue}>
                    {formatNumber(campaign.impressions)}
                  </Text>
                </View>
                <View style={styles.metric}>
                  <Text variant="bodySmall" style={styles.metricLabel}>
                    Clicks
                  </Text>
                  <Text variant="titleSmall" style={styles.metricValue}>
                    {formatNumber(campaign.clicks)}
                  </Text>
                </View>
              </View>
            </Card.Content>
          </Card>
        </TouchableOpacity>
      ))}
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
  title: {
    fontWeight: '600',
    color: '#1f2937',
  },
  campaignCard: {
    marginBottom: 12,
  },
  campaignHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 12,
  },
  campaignInfo: {
    flex: 1,
  },
  campaignName: {
    fontWeight: '600',
    color: '#1f2937',
    marginBottom: 6,
  },
  platforms: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  platformChip: {
    marginRight: 6,
    marginBottom: 4,
    height: 24,
    backgroundColor: '#e5e7eb',
  },
  platformText: {
    fontSize: 11,
    color: '#4b5563',
  },
  statusChip: {
    height: 24,
  },
  statusText: {
    fontSize: 12,
    fontWeight: '600',
    textTransform: 'capitalize',
  },
  metrics: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#f3f4f6',
  },
  metric: {
    alignItems: 'center',
  },
  metricLabel: {
    color: '#6b7280',
    marginBottom: 2,
  },
  metricValue: {
    fontWeight: '600',
    color: '#1f2937',
  },
  emptyCard: {
    margin: 16,
  },
  emptyContent: {
    alignItems: 'center',
    paddingVertical: 32,
  },
  emptyText: {
    color: '#6b7280',
    marginTop: 12,
    marginBottom: 20,
  },
  createButton: {
    borderRadius: 8,
  },
});