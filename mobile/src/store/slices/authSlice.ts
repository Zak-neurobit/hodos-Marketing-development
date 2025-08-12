import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { api, setAuthToken } from '@/services/api';

interface User {
  id: string;
  email: string;
  fullName: string;
  isVerified: boolean;
  mfaEnabled: boolean;
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  mfaRequired: boolean;
}

const initialState: AuthState = {
  user: null,
  token: null,
  isAuthenticated: false,
  isLoading: true,
  error: null,
  mfaRequired: false,
};

// Async thunks
export const login = createAsyncThunk(
  'auth/login',
  async ({ email, password }: { email: string; password: string }) => {
    const response = await api.post('/auth/login', {
      username: email,
      password,
    });
    
    const { access_token, user, mfa_required } = response.data;
    
    if (!mfa_required) {
      await AsyncStorage.setItem('token', access_token);
      setAuthToken(access_token);
    }
    
    return { token: access_token, user, mfaRequired: mfa_required };
  }
);

export const verifyMFA = createAsyncThunk(
  'auth/verifyMFA',
  async ({ code, method }: { code: string; method: string }) => {
    const response = await api.post('/mfa/verify', { code, method });
    return response.data;
  }
);

export const logout = createAsyncThunk('auth/logout', async () => {
  await AsyncStorage.removeItem('token');
  setAuthToken(null);
});

export const loadStoredAuth = createAsyncThunk(
  'auth/loadStoredAuth',
  async () => {
    const token = await AsyncStorage.getItem('token');
    if (token) {
      setAuthToken(token);
      const response = await api.get('/auth/me');
      return { token, user: response.data };
    }
    return null;
  }
);

// Slice
const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    setMFARequired: (state, action: PayloadAction<boolean>) => {
      state.mfaRequired = action.payload;
    },
  },
  extraReducers: (builder) => {
    // Login
    builder
      .addCase(login.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(login.fulfilled, (state, action) => {
        state.isLoading = false;
        state.token = action.payload.token;
        state.user = action.payload.user;
        state.mfaRequired = action.payload.mfaRequired;
        state.isAuthenticated = !action.payload.mfaRequired;
      })
      .addCase(login.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message || 'Login failed';
      });
    
    // MFA Verification
    builder
      .addCase(verifyMFA.fulfilled, (state) => {
        state.mfaRequired = false;
        state.isAuthenticated = true;
      })
      .addCase(verifyMFA.rejected, (state, action) => {
        state.error = action.error.message || 'MFA verification failed';
      });
    
    // Logout
    builder.addCase(logout.fulfilled, (state) => {
      state.user = null;
      state.token = null;
      state.isAuthenticated = false;
      state.mfaRequired = false;
    });
    
    // Load stored auth
    builder
      .addCase(loadStoredAuth.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(loadStoredAuth.fulfilled, (state, action) => {
        state.isLoading = false;
        if (action.payload) {
          state.token = action.payload.token;
          state.user = action.payload.user;
          state.isAuthenticated = true;
        }
      })
      .addCase(loadStoredAuth.rejected, (state) => {
        state.isLoading = false;
      });
  },
});

export const { clearError, setMFARequired } = authSlice.actions;
export default authSlice.reducer;