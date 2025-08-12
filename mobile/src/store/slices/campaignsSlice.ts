import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { api } from '@/services/api';

export interface Campaign {
  id: string;
  name: string;
  type: string;
  status: 'draft' | 'active' | 'paused' | 'completed';
  platforms: string[];
  budget: number;
  startDate: string;
  endDate?: string;
  metrics: {
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
    ctr: number;
    roas: number;
  };
  createdAt: string;
  updatedAt: string;
}

interface CampaignsState {
  campaigns: Campaign[];
  currentCampaign: Campaign | null;
  isLoading: boolean;
  error: string | null;
  filters: {
    status?: string;
    platform?: string;
    search?: string;
  };
  totalCount: number;
  page: number;
  pageSize: number;
}

const initialState: CampaignsState = {
  campaigns: [],
  currentCampaign: null,
  isLoading: false,
  error: null,
  filters: {},
  totalCount: 0,
  page: 1,
  pageSize: 20,
};

// Async thunks
export const fetchCampaigns = createAsyncThunk(
  'campaigns/fetchAll',
  async ({ workspaceId, filters }: { workspaceId: string; filters?: any }) => {
    const response = await api.get(`/campaigns`, {
      params: { workspace_id: workspaceId, ...filters },
    });
    return response.data;
  }
);

export const fetchCampaignById = createAsyncThunk(
  'campaigns/fetchById',
  async (campaignId: string) => {
    const response = await api.get(`/campaigns/${campaignId}`);
    return response.data;
  }
);

export const createCampaign = createAsyncThunk(
  'campaigns/create',
  async (campaignData: any) => {
    const response = await api.post('/campaigns', campaignData);
    return response.data;
  }
);

export const updateCampaign = createAsyncThunk(
  'campaigns/update',
  async ({ id, data }: { id: string; data: any }) => {
    const response = await api.put(`/campaigns/${id}`, data);
    return response.data;
  }
);

export const deleteCampaign = createAsyncThunk(
  'campaigns/delete',
  async (campaignId: string) => {
    await api.delete(`/campaigns/${campaignId}`);
    return campaignId;
  }
);

export const pauseCampaign = createAsyncThunk(
  'campaigns/pause',
  async (campaignId: string) => {
    const response = await api.post(`/campaigns/${campaignId}/pause`);
    return response.data;
  }
);

export const resumeCampaign = createAsyncThunk(
  'campaigns/resume',
  async (campaignId: string) => {
    const response = await api.post(`/campaigns/${campaignId}/resume`);
    return response.data;
  }
);

// Slice
const campaignsSlice = createSlice({
  name: 'campaigns',
  initialState,
  reducers: {
    setFilters: (state, action: PayloadAction<any>) => {
      state.filters = action.payload;
      state.page = 1;
    },
    setPage: (state, action: PayloadAction<number>) => {
      state.page = action.payload;
    },
    clearCurrentCampaign: (state) => {
      state.currentCampaign = null;
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch campaigns
    builder
      .addCase(fetchCampaigns.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchCampaigns.fulfilled, (state, action) => {
        state.isLoading = false;
        state.campaigns = action.payload.campaigns;
        state.totalCount = action.payload.total;
      })
      .addCase(fetchCampaigns.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message || 'Failed to fetch campaigns';
      });
    
    // Fetch campaign by ID
    builder
      .addCase(fetchCampaignById.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchCampaignById.fulfilled, (state, action) => {
        state.isLoading = false;
        state.currentCampaign = action.payload;
      })
      .addCase(fetchCampaignById.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message || 'Failed to fetch campaign';
      });
    
    // Create campaign
    builder
      .addCase(createCampaign.fulfilled, (state, action) => {
        state.campaigns.unshift(action.payload);
        state.totalCount += 1;
      });
    
    // Update campaign
    builder
      .addCase(updateCampaign.fulfilled, (state, action) => {
        const index = state.campaigns.findIndex(c => c.id === action.payload.id);
        if (index !== -1) {
          state.campaigns[index] = action.payload;
        }
        if (state.currentCampaign?.id === action.payload.id) {
          state.currentCampaign = action.payload;
        }
      });
    
    // Delete campaign
    builder
      .addCase(deleteCampaign.fulfilled, (state, action) => {
        state.campaigns = state.campaigns.filter(c => c.id !== action.payload);
        state.totalCount -= 1;
        if (state.currentCampaign?.id === action.payload) {
          state.currentCampaign = null;
        }
      });
    
    // Pause/Resume campaign
    builder
      .addCase(pauseCampaign.fulfilled, (state, action) => {
        const campaign = state.campaigns.find(c => c.id === action.payload.id);
        if (campaign) {
          campaign.status = 'paused';
        }
        if (state.currentCampaign?.id === action.payload.id) {
          state.currentCampaign.status = 'paused';
        }
      })
      .addCase(resumeCampaign.fulfilled, (state, action) => {
        const campaign = state.campaigns.find(c => c.id === action.payload.id);
        if (campaign) {
          campaign.status = 'active';
        }
        if (state.currentCampaign?.id === action.payload.id) {
          state.currentCampaign.status = 'active';
        }
      });
  },
});

export const { setFilters, setPage, clearCurrentCampaign, clearError } = campaignsSlice.actions;
export default campaignsSlice.reducer;