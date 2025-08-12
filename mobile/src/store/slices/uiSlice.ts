import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface UIState {
  theme: 'light' | 'dark' | 'auto';
  isOnline: boolean;
  syncStatus: 'idle' | 'syncing' | 'synced' | 'error';
  lastSyncTime: string | null;
  activeModal: string | null;
  bottomSheetOpen: boolean;
  refreshing: {
    [key: string]: boolean;
  };
}

const initialState: UIState = {
  theme: 'light',
  isOnline: true,
  syncStatus: 'idle',
  lastSyncTime: null,
  activeModal: null,
  bottomSheetOpen: false,
  refreshing: {},
};

const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    setTheme: (state, action: PayloadAction<'light' | 'dark' | 'auto'>) => {
      state.theme = action.payload;
    },
    setOnlineStatus: (state, action: PayloadAction<boolean>) => {
      state.isOnline = action.payload;
    },
    setSyncStatus: (state, action: PayloadAction<UIState['syncStatus']>) => {
      state.syncStatus = action.payload;
      if (action.payload === 'synced') {
        state.lastSyncTime = new Date().toISOString();
      }
    },
    openModal: (state, action: PayloadAction<string>) => {
      state.activeModal = action.payload;
    },
    closeModal: (state) => {
      state.activeModal = null;
    },
    toggleBottomSheet: (state, action: PayloadAction<boolean>) => {
      state.bottomSheetOpen = action.payload;
    },
    setRefreshing: (state, action: PayloadAction<{ key: string; value: boolean }>) => {
      state.refreshing[action.payload.key] = action.payload.value;
    },
  },
});

export const {
  setTheme,
  setOnlineStatus,
  setSyncStatus,
  openModal,
  closeModal,
  toggleBottomSheet,
  setRefreshing,
} = uiSlice.actions;

export default uiSlice.reducer;