import React, { useEffect } from 'react';
import {
  View,
  StyleSheet,
  ScrollView,
  RefreshControl,
  Dimensions,
} from 'react-native';
import {
  Text,
  Card,
  useTheme,
  Button,
  Avatar,
  IconButton,
  Surface,
} from 'react-native-paper';
import { LineChart, BarChart } from 'react-native-chart-kit';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { useQuery } from '@tanstack/react-query';

import { useAuth } from '@/contexts/AuthContext';
import { Header } from '@/components/common/Header';
import { MetricCard } from '@/components/dashboard/MetricCard';
import { QuickActions } from '@/components/dashboard/QuickActions';
import { RecentCampaigns } from '@/components/dashboard/RecentCampaigns';
import { AIInsights } from '@/components/dashboard/AIInsights';
import { dashboardService } from '@/services/dashboard';

const { width: screenWidth } = Dimensions.get('window');

export function DashboardScreen() {
  const theme = useTheme();
  const { user } = useAuth();

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: dashboardService.getDashboardData,
  });

  const chartConfig = {
    backgroundColor: '#fff',
    backgroundGradientFrom: '#fff',
    backgroundGradientTo: '#fff',
    decimalPlaces: 0,
    color: (opacity = 1) => `rgba(99, 102, 241, ${opacity})`,
    labelColor: (opacity = 1) => `rgba(0, 0, 0, ${opacity})`,
    style: {
      borderRadius: 16,
    },
    propsForDots: {
      r: '6',
      strokeWidth: '2',
      stroke: '#6366f1',
    },
  };

  return (
    <View style={styles.container}>
      <Header title="Dashboard" />
      
      <ScrollView
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={isLoading}
            onRefresh={refetch}
            colors={[theme.colors.primary]}
          />
        }
      >
        {/* Welcome Section */}
        <Surface style={styles.welcomeCard}>
          <View style={styles.welcomeHeader}>
            <View style={styles.welcomeText}>
              <Text variant="headlineSmall" style={styles.welcomeTitle}>
                Welcome back, {user?.fullName?.split(' ')[0] || 'there'}!
              </Text>
              <Text variant="bodyMedium" style={styles.welcomeSubtitle}>
                Here's what's happening with your campaigns today
              </Text>
            </View>
            <Avatar.Image
              size={48}
              source={{ uri: user?.avatar || 'https://via.placeholder.com/48' }}
            />
          </View>
        </Surface>

        {/* Quick Actions */}
        <QuickActions />

        {/* Metrics Overview */}
        <View style={styles.metricsContainer}>
          <MetricCard
            title="Total Campaigns"
            value={data?.metrics.totalCampaigns || 0}
            change={12}
            icon="bullhorn"
            color="#6366f1"
          />
          <MetricCard
            title="Active Ads"
            value={data?.metrics.activeAds || 0}
            change={8}
            icon="play-circle"
            color="#10b981"
          />
          <MetricCard
            title="Total Spend"
            value={`$${data?.metrics.totalSpend || 0}`}
            change={-5}
            icon="cash"
            color="#f59e0b"
          />
          <MetricCard
            title="Conversions"
            value={data?.metrics.conversions || 0}
            change={25}
            icon="trending-up"
            color="#ef4444"
          />
        </View>

        {/* Performance Chart */}
        <Card style={styles.chartCard}>
          <Card.Content>
            <View style={styles.chartHeader}>
              <Text variant="titleMedium" style={styles.chartTitle}>
                Performance Overview
              </Text>
              <Button mode="text" compact>
                View Details
              </Button>
            </View>
            
            <LineChart
              data={{
                labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                datasets: [
                  {
                    data: data?.performanceData || [0, 0, 0, 0, 0, 0, 0],
                  },
                ],
              }}
              width={screenWidth - 64}
              height={220}
              chartConfig={chartConfig}
              bezier
              style={styles.chart}
            />
          </Card.Content>
        </Card>

        {/* Platform Distribution */}
        <Card style={styles.chartCard}>
          <Card.Content>
            <Text variant="titleMedium" style={styles.chartTitle}>
              Platform Distribution
            </Text>
            
            <BarChart
              data={{
                labels: ['FB', 'Google', 'TikTok', 'LinkedIn'],
                datasets: [
                  {
                    data: data?.platformData || [0, 0, 0, 0],
                  },
                ],
              }}
              width={screenWidth - 64}
              height={200}
              chartConfig={chartConfig}
              style={styles.chart}
              showValuesOnTopOfBars
            />
          </Card.Content>
        </Card>

        {/* AI Insights */}
        <AIInsights insights={data?.aiInsights} />

        {/* Recent Campaigns */}
        <RecentCampaigns campaigns={data?.recentCampaigns} />

        <View style={styles.bottomSpacing} />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  welcomeCard: {
    margin: 16,
    padding: 20,
    borderRadius: 16,
    elevation: 2,
  },
  welcomeHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  welcomeText: {
    flex: 1,
  },
  welcomeTitle: {
    fontWeight: 'bold',
    color: '#1f2937',
  },
  welcomeSubtitle: {
    color: '#6b7280',
    marginTop: 4,
  },
  metricsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 8,
    marginTop: 8,
  },
  chartCard: {
    margin: 16,
    borderRadius: 16,
  },
  chartHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  chartTitle: {
    fontWeight: '600',
    color: '#1f2937',
  },
  chart: {
    marginVertical: 8,
    borderRadius: 16,
  },
  bottomSpacing: {
    height: 100,
  },
});