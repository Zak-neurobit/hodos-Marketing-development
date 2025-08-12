import axios, { AxiosError } from 'axios';
import { Platform } from 'react-native';
import Config from 'react-native-config';
import Toast from 'react-native-toast-message';

// API Configuration
const API_BASE_URL = Config.API_URL || 'http://localhost:8001/api/v1';
const API_TIMEOUT = 30000; // 30 seconds

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: API_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
    'X-Platform': Platform.OS,
    'X-Platform-Version': Platform.Version,
  },
});

// Auth token management
let authToken: string | null = null;

export const setAuthToken = (token: string | null) => {
  authToken = token;
  if (token) {
    api.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  } else {
    delete api.defaults.headers.common['Authorization'];
  }
};

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    if (authToken) {
      config.headers.Authorization = `Bearer ${authToken}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response) {
      const { status, data } = error.response as any;
      const message = data?.detail || data?.message || 'An error occurred';

      switch (status) {
        case 401:
          // Handle unauthorized - will be handled by auth state
          break;
        case 403:
          if (data?.code === 'MFA_REQUIRED') {
            // Handle MFA required
            Toast.show({
              type: 'info',
              text1: 'Authentication Required',
              text2: 'Please complete 2FA verification',
            });
          } else {
            Toast.show({
              type: 'error',
              text1: 'Access Denied',
              text2: 'You do not have permission to perform this action',
            });
          }
          break;
        case 404:
          Toast.show({
            type: 'error',
            text1: 'Not Found',
            text2: 'The requested resource was not found',
          });
          break;
        case 422:
          Toast.show({
            type: 'error',
            text1: 'Validation Error',
            text2: message,
          });
          break;
        case 500:
          Toast.show({
            type: 'error',
            text1: 'Server Error',
            text2: 'Something went wrong. Please try again later.',
          });
          break;
        default:
          if (message && status !== 401) {
            Toast.show({
              type: 'error',
              text1: 'Error',
              text2: message,
            });
          }
      }
    } else if (error.request) {
      Toast.show({
        type: 'error',
        text1: 'Network Error',
        text2: 'Please check your internet connection',
      });
    }

    return Promise.reject(error);
  }
);

export { api };