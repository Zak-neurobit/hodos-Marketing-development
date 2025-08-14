/**
 * Optimized API client with caching, retry logic, and error handling
 */

import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'
import { z } from 'zod'
import type {
  CampaignCreateData,
  CampaignUpdateData,
  WorkspaceUpdateData,
  CampaignAnalyticsParams,
  AIContentOptions,
  QueuedRequest
} from '@/types'

// Error schemas
const ApiErrorSchema = z.object({
  detail: z.string(),
  type: z.string().optional(),
  request_id: z.string().optional(),
})

type ApiError = z.infer<typeof ApiErrorSchema>

// Custom error class
export class ApiClientError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public data?: ApiError,
    public requestId?: string
  ) {
    super(message)
    this.name = 'ApiClientError'
  }
}

// Request interceptor for auth
const authInterceptor = (config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token')
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
}

// Response interceptor for error handling
const errorInterceptor = async (error: AxiosError) => {
  if (error.response) {
    const { status, data, headers } = error.response
    const requestId = headers['x-request-id']
    
    // Parse error response
    let apiError: ApiError | undefined
    try {
      apiError = ApiErrorSchema.parse(data)
    } catch {
      // Invalid error format
    }
    
    // Handle specific status codes
    switch (status) {
      case 401:
        // Token expired - try to refresh
        const refreshToken = localStorage.getItem('refresh_token')
        if (refreshToken && !error.config?.url?.includes('/auth/refresh')) {
          try {
            const response = await apiClient.post('/auth/refresh', {
              refresh_token: refreshToken
            })
            
            // Update tokens
            localStorage.setItem('access_token', response.data.access_token)
            if (response.data.refresh_token) {
              localStorage.setItem('refresh_token', response.data.refresh_token)
            }
            
            // Retry original request
            if (error.config) {
              error.config.headers.Authorization = `Bearer ${response.data.access_token}`
              return apiClient.request(error.config)
            }
          } catch {
            // Refresh failed - redirect to login
            localStorage.removeItem('access_token')
            localStorage.removeItem('refresh_token')
            window.location.href = '/login'
          }
        } else {
          // No refresh token - redirect to login
          window.location.href = '/login'
        }
        break
        
      case 429:
        // Rate limited - check retry-after header
        const retryAfter = headers['retry-after']
        throw new ApiClientError(
          `Rate limit exceeded. Retry after ${retryAfter} seconds`,
          status,
          apiError,
          requestId
        )
        
      case 500:
      case 502:
      case 503:
      case 504:
        // Server errors
        throw new ApiClientError(
          'Server error. Please try again later.',
          status,
          apiError,
          requestId
        )
    }
    
    // Generic error
    throw new ApiClientError(
      apiError?.detail || 'An error occurred',
      status,
      apiError,
      requestId
    )
  } else if (error.request) {
    // Network error
    throw new ApiClientError('Network error. Please check your connection.', 0)
  } else {
    // Unknown error
    throw new ApiClientError('An unexpected error occurred', 0)
  }
}

// Create axios instance
const createApiClient = (): AxiosInstance => {
  const baseURL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
  
  const client = axios.create({
    baseURL,
    timeout: 30000,
    headers: {
      'Content-Type': 'application/json',
    },
  })
  
  // Add interceptors
  client.interceptors.request.use(authInterceptor)
  client.interceptors.response.use(
    response => response,
    errorInterceptor
  )
  
  return client
}

// Global API client instance
export const apiClient = createApiClient()

// Typed API methods
export const api = {
  // Auth
  auth: {
    login: (data: { email: string; password: string }) =>
      apiClient.post('/api/v1/auth/login', data),
    
    register: (data: { email: string; password: string; name: string }) =>
      apiClient.post('/api/v1/auth/register', data),
    
    logout: () =>
      apiClient.post('/api/v1/auth/logout'),
    
    me: () =>
      apiClient.get('/api/v1/auth/me'),
    
    refresh: (refreshToken: string) =>
      apiClient.post('/api/v1/auth/refresh', { refresh_token: refreshToken }),
  },
  
  // Campaigns
  campaigns: {
    list: (params?: { page?: number; limit?: number; status?: string }) =>
      apiClient.get('/api/v1/campaigns', { params }),
    
    get: (id: string) =>
      apiClient.get(`/api/v1/campaigns/${id}`),
    
    create: (data: CampaignCreateData) =>
      apiClient.post('/api/v1/campaigns', data),
    
    update: (id: string, data: CampaignUpdateData) =>
      apiClient.put(`/api/v1/campaigns/${id}`, data),
    
    delete: (id: string) =>
      apiClient.delete(`/api/v1/campaigns/${id}`),
    
    analytics: (id: string, params?: { start_date?: string; end_date?: string }) =>
      apiClient.get(`/api/v1/campaigns/${id}/analytics`, { params }),
  },
  
  // Workspaces
  workspaces: {
    list: () =>
      apiClient.get('/api/v1/workspaces'),
    
    get: (id: string) =>
      apiClient.get(`/api/v1/workspaces/${id}`),
    
    create: (data: { name: string; description?: string }) =>
      apiClient.post('/api/v1/workspaces', data),
    
    update: (id: string, data: WorkspaceUpdateData) =>
      apiClient.put(`/api/v1/workspaces/${id}`, data),
    
    delete: (id: string) =>
      apiClient.delete(`/api/v1/workspaces/${id}`),
    
    members: (id: string) =>
      apiClient.get(`/api/v1/workspaces/${id}/members`),
  },
  
  // Analytics
  analytics: {
    overview: (workspaceId: string, params?: { period?: string }) =>
      apiClient.get(`/api/v1/analytics/overview`, { 
        params: { workspace_id: workspaceId, ...params } 
      }),
    
    campaigns: (workspaceId: string, params?: CampaignAnalyticsParams) =>
      apiClient.get(`/api/v1/analytics/campaigns`, {
        params: { workspace_id: workspaceId, ...params }
      }),
    
    export: (workspaceId: string, format: 'csv' | 'xlsx' | 'pdf') =>
      apiClient.get(`/api/v1/analytics/export`, {
        params: { workspace_id: workspaceId, format },
        responseType: 'blob'
      }),
  },
  
  // AI Content
  aiContent: {
    generate: (data: { prompt: string; type: string; options?: AIContentOptions }) =>
      apiClient.post('/api/v1/ai/content/generate', data),
    
    optimize: (data: { content: string; goal: string }) =>
      apiClient.post('/api/v1/ai/content/optimize', data),
    
    analyze: (data: { content: string }) =>
      apiClient.post('/api/v1/ai/content/analyze', data),
  },
}

// Request queue for offline support
class RequestQueue {
  private queue: QueuedRequest[] = []
  
  add(request: () => Promise<unknown>) {
    const id = Math.random().toString(36).substr(2, 9)
    this.queue.push({
      id,
      request,
      timestamp: Date.now()
    })
    
    // Try to process queue
    this.process()
    
    return id
  }
  
  async process() {
    if (!navigator.onLine || this.queue.length === 0) {
      return
    }
    
    const item = this.queue[0]
    
    try {
      await item.request()
      this.queue.shift() // Remove successful request
      
      // Process next item
      if (this.queue.length > 0) {
        this.process()
      }
    } catch (_error) {
      // Retry later
      setTimeout(() => this.process(), 5000)
    }
  }
  
  clear() {
    this.queue = []
  }
  
  get pending() {
    return this.queue.length
  }
}

export const requestQueue = new RequestQueue()

// Listen for online/offline events
if (typeof window !== 'undefined') {
  window.addEventListener('online', () => {
    requestQueue.process()
  })
}

// Utility functions
export const downloadFile = (blob: Blob, filename: string) => {
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  window.URL.revokeObjectURL(url)
}

export const formatApiError = (error: unknown): string => {
  if (error instanceof ApiClientError) {
    return error.message
  }
  
  if (error instanceof Error) {
    return error.message
  }
  
  return 'An unexpected error occurred'
}