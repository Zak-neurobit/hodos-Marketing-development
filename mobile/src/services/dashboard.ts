import { api } from './api';

interface DashboardData {
  metrics: {
    totalCampaigns: number;
    activeAds: number;
    totalSpend: number;
    conversions: number;
  };
  performanceData: number[];
  platformData: number[];
  recentCampaigns: Array<{
    id: string;
    name: string;
    status: string;
    platforms: string[];
    spend: number;
    impressions: number;
    clicks: number;
  }>;
  aiInsights: Array<{
    id: string;
    type: string;
    title: string;
    description: string;
  }>;
}

class DashboardService {
  async getDashboardData(): Promise<DashboardData> {
    try {
      const response = await api.get('/analytics/dashboard');
      return response.data;
    } catch (error) {
      // Return mock data for development
      return {
        metrics: {
          totalCampaigns: 12,
          activeAds: 8,
          totalSpend: 45632,
          conversions: 1243,
        },
        performanceData: [65, 78, 82, 71, 89, 95, 88],
        platformData: [4500, 3200, 2100, 1800],
        recentCampaigns: [
          {
            id: '1',
            name: 'Summer Sale Campaign',
            status: 'active',
            platforms: ['Facebook', 'Instagram'],
            spend: 2450,
            impressions: 125000,
            clicks: 3200,
          },
          {
            id: '2',
            name: 'Product Launch',
            status: 'paused',
            platforms: ['Google', 'YouTube'],
            spend: 1850,
            impressions: 89000,
            clicks: 2100,
          },
        ],
        aiInsights: [
          {
            id: '1',
            type: 'optimization',
            title: 'Budget Optimization Opportunity',
            description: 'Shift $500 from Facebook to TikTok for 23% better ROI',
          },
          {
            id: '2',
            type: 'warning',
            title: 'High CPC Alert',
            description: 'Your Google Ads CPC is 35% above industry average',
          },
        ],
      };
    }
  }

  async getQuickStats(workspaceId: string) {
    const response = await api.get(`/analytics/quick-stats`, {
      params: { workspace_id: workspaceId },
    });
    return response.data;
  }

  async getRecentActivity(workspaceId: string) {
    const response = await api.get(`/activity/recent`, {
      params: { workspace_id: workspaceId, limit: 10 },
    });
    return response.data;
  }
}

export const dashboardService = new DashboardService();