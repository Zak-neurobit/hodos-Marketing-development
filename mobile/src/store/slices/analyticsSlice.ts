import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { api } from '@/services/api';

interface AnalyticsMetrics {
  impressions: number;
  clicks: number;
  conversions: number;
  spend: number;
  revenue: number;
  ctr: number;
  conversionRate: number;
  roas: number;
  cpc: number;
  cpm: number;
}

interface TimeSeriesData {
  date: string;
  value: number;
}

interface PlatformMetrics {
  platform: string;
  metrics: AnalyticsMetrics;
}

interface AnalyticsState {
  overview: AnalyticsMetrics | null;
  timeSeries: {
    impressions: TimeSeriesData[];
    clicks: TimeSeriesData[];
    conversions: TimeSeriesData[];
    spend: TimeSeriesData[];
  };
  platformBreakdown: PlatformMetrics[];
  predictions: {
    nextWeekConversions: number;
    nextWeekSpend: number;
    recommendedBudgetAdjustment: number;
  } | null;
  isLoading: boolean;
  error: string | null;
  dateRange: {
    start: string;
    end: string;
  };
}

const initialState: AnalyticsState = {
  overview: null,
  timeSeries: {
    impressions: [],
    clicks: [],
    conversions: [],
    spend: [],
  },
  platformBreakdown: [],
  predictions: null,
  isLoading: false,
  error: null,
  dateRange: {
    start: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString(),
    end: new Date().toISOString(),
  },
};

// Async thunks
export const fetchAnalyticsOverview = createAsyncThunk(
  'analytics/fetchOverview',
  async ({ workspaceId, dateRange }: { workspaceId: string; dateRange: any }) => {
    const response = await api.get(`/analytics/overview`, {
      params: { workspace_id: workspaceId, ...dateRange },
    });
    return response.data;
  }
);

export const fetchTimeSeries = createAsyncThunk(
  'analytics/fetchTimeSeries',
  async ({ workspaceId, metric, dateRange }: { workspaceId: string; metric: string; dateRange: any }) => {
    const response = await api.get(`/analytics/timeseries`, {
      params: { workspace_id: workspaceId, metric, ...dateRange },
    });
    return { metric, data: response.data };
  }
);

export const fetchPlatformBreakdown = createAsyncThunk(
  'analytics/fetchPlatformBreakdown',
  async ({ workspaceId, dateRange }: { workspaceId: string; dateRange: any }) => {
    const response = await api.get(`/analytics/platforms`, {
      params: { workspace_id: workspaceId, ...dateRange },
    });
    return response.data;
  }
);

export const fetchPredictions = createAsyncThunk(
  'analytics/fetchPredictions',
  async (workspaceId: string) => {
    const response = await api.get(`/ml/predictions/overview`, {
      params: { workspace_id: workspaceId },
    });
    return response.data;
  }
);

// Slice
const analyticsSlice = createSlice({
  name: 'analytics',
  initialState,
  reducers: {
    setDateRange: (state, action: PayloadAction<{ start: string; end: string }>) => {
      state.dateRange = action.payload;
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Overview
    builder
      .addCase(fetchAnalyticsOverview.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchAnalyticsOverview.fulfilled, (state, action) => {
        state.isLoading = false;
        state.overview = action.payload.metrics;
      })
      .addCase(fetchAnalyticsOverview.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message || 'Failed to fetch analytics';
      });
    
    // Time series
    builder
      .addCase(fetchTimeSeries.fulfilled, (state, action) => {
        const { metric, data } = action.payload;
        state.timeSeries[metric as keyof typeof state.timeSeries] = data;
      });
    
    // Platform breakdown
    builder
      .addCase(fetchPlatformBreakdown.fulfilled, (state, action) => {
        state.platformBreakdown = action.payload.platforms;
      });
    
    // Predictions
    builder
      .addCase(fetchPredictions.fulfilled, (state, action) => {
        state.predictions = action.payload;
      });
  },
});

export const { setDateRange, clearError } = analyticsSlice.actions;
export default analyticsSlice.reducer;