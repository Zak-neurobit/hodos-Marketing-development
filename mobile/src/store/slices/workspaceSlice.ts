import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { api } from '@/services/api';

interface Workspace {
  id: string;
  name: string;
  industry: string;
  settings: any;
  createdAt: string;
  role: 'owner' | 'admin' | 'member';
}

interface WorkspaceState {
  workspaces: Workspace[];
  currentWorkspace: Workspace | null;
  isLoading: boolean;
  error: string | null;
}

const initialState: WorkspaceState = {
  workspaces: [],
  currentWorkspace: null,
  isLoading: false,
  error: null,
};

// Async thunks
export const fetchWorkspaces = createAsyncThunk(
  'workspace/fetchAll',
  async () => {
    const response = await api.get('/workspaces');
    return response.data;
  }
);

export const selectWorkspace = createAsyncThunk(
  'workspace/select',
  async (workspaceId: string) => {
    await AsyncStorage.setItem('selectedWorkspaceId', workspaceId);
    const response = await api.get(`/workspaces/${workspaceId}`);
    return response.data;
  }
);

export const createWorkspace = createAsyncThunk(
  'workspace/create',
  async (data: any) => {
    const response = await api.post('/workspaces', data);
    return response.data;
  }
);

export const updateWorkspace = createAsyncThunk(
  'workspace/update',
  async ({ id, data }: { id: string; data: any }) => {
    const response = await api.put(`/workspaces/${id}`, data);
    return response.data;
  }
);

// Slice
const workspaceSlice = createSlice({
  name: 'workspace',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch workspaces
    builder
      .addCase(fetchWorkspaces.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchWorkspaces.fulfilled, (state, action) => {
        state.isLoading = false;
        state.workspaces = action.payload.workspaces;
        
        // Auto-select first workspace if none selected
        if (!state.currentWorkspace && action.payload.workspaces.length > 0) {
          state.currentWorkspace = action.payload.workspaces[0];
        }
      })
      .addCase(fetchWorkspaces.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message || 'Failed to fetch workspaces';
      });
    
    // Select workspace
    builder
      .addCase(selectWorkspace.fulfilled, (state, action) => {
        state.currentWorkspace = action.payload;
      });
    
    // Create workspace
    builder
      .addCase(createWorkspace.fulfilled, (state, action) => {
        state.workspaces.push(action.payload);
        state.currentWorkspace = action.payload;
      });
    
    // Update workspace
    builder
      .addCase(updateWorkspace.fulfilled, (state, action) => {
        const index = state.workspaces.findIndex(w => w.id === action.payload.id);
        if (index !== -1) {
          state.workspaces[index] = action.payload;
        }
        if (state.currentWorkspace?.id === action.payload.id) {
          state.currentWorkspace = action.payload;
        }
      });
  },
});

export const { clearError } = workspaceSlice.actions;
export default workspaceSlice.reducer;