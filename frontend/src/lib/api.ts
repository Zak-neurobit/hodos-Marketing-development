'use client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001'

export interface ApiResponse<T = any> {
  data?: T
  error?: string
  message?: string
  success: boolean
}

export interface DashboardData {
  stats: {
    activeCampaigns: number
    runningAgents: number
    todaySpend: number
    conversionRate: number
  }
  recentActivity: Array<{
    id: string
    type: string
    message: string
    timestamp: string
    status: 'success' | 'warning' | 'error' | 'info'
  }>
  performanceChart: Array<{
    date: string
    spend: number
    conversions: number
    revenue: number
  }>
  todos: Array<{
    id: string
    task: string
    completed: boolean
    priority: 'high' | 'medium' | 'low'
  }>
}

export interface Campaign {
  id: string
  name: string
  status: 'active' | 'paused' | 'draft' | 'completed'
  budget: number
  spent: number
  conversions: number
  roi: number
  startDate: string
  endDate?: string
  platform: string[]
  createdAt: string
  updatedAt: string
}

export interface Agent {
  id: string
  name: string
  type: string
  status: 'running' | 'idle' | 'stopped' | 'error'
  description: string
  tasksCompleted: number
  performanceScore: number
  lastActivity: string
  configuration: Record<string, any>
}

export interface CreateCampaignData {
  name: string
  objective: string
  budget: number
  targetAudience: {
    location: string[]
    demographics: Record<string, any>
    interests: string[]
  }
  creative: {
    images: string[]
    copy: string
  }
  schedule: {
    startDate: string
    endDate?: string
    dayparting?: Record<string, any>
  }
}

export interface UserSettings {
  profile: {
    name: string
    email: string
    avatar?: string
    company: string
  }
  notifications: {
    email: boolean
    inApp: boolean
    alerts: boolean
  }
  integrations: Array<{
    id: string
    name: string
    connected: boolean
    lastSync?: string
  }>
  billing: {
    plan: string
    status: string
    nextPayment?: string
  }
}

class ApiClient {
  private baseURL: string
  private headers: HeadersInit

  constructor() {
    this.baseURL = API_BASE_URL
    this.headers = {
      'Content-Type': 'application/json',
    }
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    try {
      const url = `${this.baseURL}${endpoint}`
      const config: RequestInit = {
        ...options,
        headers: {
          ...this.headers,
          ...options.headers,
        },
      }

      console.log(`API Request: ${options.method || 'GET'} ${url}`)
      
      const response = await fetch(url, config)
      
      // Handle different response types
      const contentType = response.headers.get('content-type')
      let data: any = null
      
      if (contentType && contentType.includes('application/json')) {
        data = await response.json()
      } else {
        const text = await response.text()
        data = text ? { message: text } : null
      }

      if (!response.ok) {
        return {
          success: false,
          error: data?.error || data?.detail || `HTTP error! status: ${response.status}`,
          data: data
        }
      }

      return {
        success: true,
        data: data,
        message: data?.message
      }
    } catch (error) {
      console.error('API Error:', error)
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Network error occurred'
      }
    }
  }

  // Dashboard API
  async fetchDashboardData(): Promise<ApiResponse<DashboardData>> {
    // Mock data for now since backend might not have this endpoint
    const mockData: DashboardData = {
      stats: {
        activeCampaigns: 12,
        runningAgents: 65,
        todaySpend: 2840,
        conversionRate: 12.5
      },
      recentActivity: [
        {
          id: '1',
          type: 'campaign',
          message: 'Personal Injury Campaign generated 5 new leads',
          timestamp: new Date().toISOString(),
          status: 'success'
        },
        {
          id: '2',
          type: 'agent',
          message: 'SEO Optimizer Agent completed keyword analysis',
          timestamp: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
          status: 'info'
        },
        {
          id: '3',
          type: 'alert',
          message: 'Budget threshold reached for Google Ads campaign',
          timestamp: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
          status: 'warning'
        }
      ],
      performanceChart: Array.from({ length: 7 }, (_, i) => ({
        date: new Date(Date.now() - (6 - i) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
        spend: Math.floor(Math.random() * 1000) + 500,
        conversions: Math.floor(Math.random() * 50) + 10,
        revenue: Math.floor(Math.random() * 5000) + 2000
      })),
      todos: [
        { id: '1', task: 'Review Facebook Ads performance', completed: false, priority: 'high' },
        { id: '2', task: 'Update landing page copy', completed: false, priority: 'medium' },
        { id: '3', task: 'Schedule client meeting', completed: true, priority: 'low' }
      ]
    }

    return { success: true, data: mockData }
  }

  // Campaign API
  async getCampaigns(): Promise<ApiResponse<Campaign[]>> {
    const mockCampaigns: Campaign[] = [
      {
        id: '1',
        name: 'Personal Injury Lead Generation',
        status: 'active',
        budget: 5000,
        spent: 3200,
        conversions: 45,
        roi: 340,
        startDate: '2024-01-15',
        platform: ['Google Ads', 'Facebook'],
        createdAt: '2024-01-15T10:00:00Z',
        updatedAt: '2024-01-20T15:30:00Z'
      },
      {
        id: '2',
        name: 'Family Law Consultation Ads',
        status: 'active',
        budget: 3000,
        spent: 1800,
        conversions: 23,
        roi: 280,
        startDate: '2024-01-10',
        platform: ['Facebook', 'LinkedIn'],
        createdAt: '2024-01-10T09:00:00Z',
        updatedAt: '2024-01-18T11:15:00Z'
      },
      {
        id: '3',
        name: 'Criminal Defense Awareness',
        status: 'paused',
        budget: 2000,
        spent: 1200,
        conversions: 12,
        roi: 150,
        startDate: '2024-01-05',
        platform: ['Google Ads'],
        createdAt: '2024-01-05T14:00:00Z',
        updatedAt: '2024-01-15T16:45:00Z'
      }
    ]

    return { success: true, data: mockCampaigns }
  }

  async createCampaign(data: CreateCampaignData): Promise<ApiResponse<Campaign>> {
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    const newCampaign: Campaign = {
      id: Math.random().toString(36).substr(2, 9),
      name: data.name,
      status: 'draft',
      budget: data.budget,
      spent: 0,
      conversions: 0,
      roi: 0,
      startDate: data.schedule.startDate,
      endDate: data.schedule.endDate,
      platform: ['Google Ads'],
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString()
    }

    return { success: true, data: newCampaign }
  }

  // Agent API
  async getAgents(): Promise<ApiResponse<Agent[]>> {
    const mockAgents: Agent[] = [
      {
        id: '1',
        name: 'Personal Injury Lead Agent',
        type: 'Lead Generation',
        status: 'running',
        description: 'Specializes in generating high-quality personal injury leads',
        tasksCompleted: 342,
        performanceScore: 94,
        lastActivity: new Date().toISOString(),
        configuration: {}
      },
      {
        id: '2',
        name: 'SEO Optimizer Agent',
        type: 'SEO',
        status: 'running',
        description: 'Optimizes website content for search engines',
        tasksCompleted: 156,
        performanceScore: 89,
        lastActivity: new Date(Date.now() - 1000 * 60 * 15).toISOString(),
        configuration: {}
      },
      {
        id: '3',
        name: 'Social Media Content Agent',
        type: 'Content Creation',
        status: 'idle',
        description: 'Creates engaging social media content',
        tasksCompleted: 78,
        performanceScore: 87,
        lastActivity: new Date(Date.now() - 1000 * 60 * 60 * 2).toISOString(),
        configuration: {}
      }
    ]

    return { success: true, data: mockAgents }
  }

  async startAgent(agentId: string): Promise<ApiResponse<void>> {
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 500))
    return { success: true, message: 'Agent started successfully' }
  }

  async stopAgent(agentId: string): Promise<ApiResponse<void>> {
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 500))
    return { success: true, message: 'Agent stopped successfully' }
  }

  // Settings API
  async getUserSettings(): Promise<ApiResponse<UserSettings>> {
    const mockSettings: UserSettings = {
      profile: {
        name: 'John Doe',
        email: 'john@lawfirm.com',
        avatar: '',
        company: 'Doe & Associates Law Firm'
      },
      notifications: {
        email: true,
        inApp: true,
        alerts: true
      },
      integrations: [
        { id: '1', name: 'Google Ads', connected: true, lastSync: new Date().toISOString() },
        { id: '2', name: 'Facebook Ads', connected: true, lastSync: new Date().toISOString() },
        { id: '3', name: 'LinkedIn Ads', connected: false },
        { id: '4', name: 'GoHighLevel', connected: true, lastSync: new Date().toISOString() }
      ],
      billing: {
        plan: 'Premium',
        status: 'active',
        nextPayment: '2024-02-15'
      }
    }

    return { success: true, data: mockSettings }
  }

  async updateUserSettings(settings: Partial<UserSettings>): Promise<ApiResponse<UserSettings>> {
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    // Return updated settings
    const currentSettings = await this.getUserSettings()
    if (currentSettings.success && currentSettings.data) {
      const updatedSettings = { ...currentSettings.data, ...settings }
      return { success: true, data: updatedSettings }
    }
    
    return { success: false, error: 'Failed to update settings' }
  }

  // Health check
  async healthCheck(): Promise<ApiResponse<{ status: string; timestamp: string }>> {
    return this.request('/health')
  }
}

export const api = new ApiClient()

// Utility functions for common patterns
export function useApiCall<T>(
  apiCall: () => Promise<ApiResponse<T>>,
  onSuccess?: (data: T) => void,
  onError?: (error: string) => void
) {
  return async () => {
    try {
      const response = await apiCall()
      if (response.success && response.data) {
        onSuccess?.(response.data)
        return response.data
      } else {
        onError?.(response.error || 'Unknown error occurred')
        throw new Error(response.error || 'Unknown error occurred')
      }
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Network error'
      onError?.(errorMessage)
      throw error
    }
  }
}