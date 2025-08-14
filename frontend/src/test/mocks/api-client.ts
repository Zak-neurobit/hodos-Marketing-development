import { vi } from 'vitest'

// Mock implementation of api-client for testing
export const apiClient = {
  get: vi.fn(),
  post: vi.fn(),
  put: vi.fn(),
  patch: vi.fn(),
  delete: vi.fn(),
}

// Mock specific API methods
export const mockApiResponses = {
  campaigns: {
    list: () => ({
      data: [
        {
          id: '1',
          name: 'Test Campaign',
          status: 'active',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      pages: 1,
    }),
    get: (id: string) => ({
      id,
      name: 'Test Campaign',
      status: 'active',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    }),
  },
  analytics: {
    dashboard: () => ({
      visitors: 1234,
      pageViews: 5678,
      conversionRate: 3.2,
      revenue: 12345.67,
    }),
  },
}

// Helper to reset all mocks
export const resetApiMocks = () => {
  apiClient.get.mockReset()
  apiClient.post.mockReset()
  apiClient.put.mockReset()
  apiClient.patch.mockReset()
  apiClient.delete.mockReset()
}