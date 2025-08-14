/**
 * Shared TypeScript type definitions
 */

// User types
export interface User {
  id: string
  email: string
  name: string
  role?: string
  created_at?: string
  updated_at?: string
}

// Campaign types
export interface Campaign {
  id: string
  name: string
  description?: string
  platform: string
  status: 'active' | 'paused' | 'completed' | 'draft'
  budget: number
  spend: number
  impressions: number
  clicks: number
  conversions: number
  start_date?: string
  end_date?: string
  created_at?: string
  updated_at?: string
}

export interface CampaignCreateData {
  name: string
  description?: string
  platform: string
  budget: number
  start_date?: string
  end_date?: string
  targeting?: CampaignTargeting
}

export interface CampaignUpdateData {
  name?: string
  description?: string
  status?: Campaign['status']
  budget?: number
  end_date?: string
  targeting?: CampaignTargeting
}

export interface CampaignTargeting {
  age_range?: [number, number]
  gender?: 'all' | 'male' | 'female' | 'other'
  locations?: string[]
  interests?: string[]
  custom_audiences?: string[]
}

// Workspace types
export interface Workspace {
  id: string
  name: string
  description?: string
  owner_id: string
  created_at: string
  updated_at: string
}

export interface WorkspaceUpdateData {
  name?: string
  description?: string
}

// Analytics types
export interface AnalyticsParams {
  period?: '7d' | '30d' | '90d' | 'custom'
  start_date?: string
  end_date?: string
  metrics?: string[]
  group_by?: 'day' | 'week' | 'month'
}

export interface CampaignAnalyticsParams extends AnalyticsParams {
  campaign_ids?: string[]
  platforms?: string[]
  statuses?: Campaign['status'][]
}

// AI Content types
export interface AIContentOptions {
  tone?: 'professional' | 'casual' | 'friendly' | 'urgent'
  length?: 'short' | 'medium' | 'long'
  platform?: string
  keywords?: string[]
}

// WebSocket message types
export interface WebSocketMessagePayload {
  campaign_metrics?: {
    campaign_id: string
    metrics: Record<string, number>
    timestamp: string
  }
  campaign_status?: {
    campaign_id: string
    status: Campaign['status']
    reason?: string
  }
  agent_status?: {
    agent_id: string
    status: 'idle' | 'working' | 'error'
    current_task?: string
  }
  notification?: {
    id: string
    title: string
    message: string
    type: 'info' | 'warning' | 'error' | 'success'
    timestamp: string
  }
  [key: string]: unknown
}

// Agent command types
export interface AgentCommandParams {
  action?: string
  target_id?: string
  config?: Record<string, unknown>
  priority?: 'low' | 'medium' | 'high'
}

// Auth types
export interface LoginCredentials {
  email: string
  password: string
}

export interface RegisterData extends LoginCredentials {
  name: string
}

export interface AuthTokens {
  access_token: string
  refresh_token?: string
  token_type: string
  expires_in?: number
}

// Request queue types
export interface QueuedRequest {
  id: string
  request: () => Promise<unknown>
  timestamp: number
}