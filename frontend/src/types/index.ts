/**
 * Shared TypeScript type definitions
 */

// User types
export interface User {
  id: string;
  email: string;
  name: string;
  role?: string;
  created_at?: string;
  updated_at?: string;
}

// Campaign types
export interface Campaign {
  id: string;
  name: string;
  description?: string;
  platform: string;
  status: "active" | "paused" | "completed" | "draft";
  budget: number;
  spend: number;
  impressions: number;
  clicks: number;
  conversions: number;
  start_date?: string;
  end_date?: string;
  created_at?: string;
  updated_at?: string;
}

export interface CampaignCreateData {
  name: string;
  description?: string;
  platform: string;
  budget: number;
  start_date?: string;
  end_date?: string;
  targeting?: CampaignTargeting;
}

export interface CampaignUpdateData {
  name?: string;
  description?: string;
  status?: Campaign["status"];
  budget?: number;
  end_date?: string;
  targeting?: CampaignTargeting;
}

export interface CampaignTargeting {
  age_range?: [number, number];
  gender?: "all" | "male" | "female" | "other";
  locations?: string[];
  interests?: string[];
  custom_audiences?: string[];
}

// Workspace types
export interface Workspace {
  id: string;
  name: string;
  description?: string;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface WorkspaceUpdateData {
  name?: string;
  description?: string;
}

// Analytics types
export interface AnalyticsParams {
  period?: "7d" | "30d" | "90d" | "custom";
  start_date?: string;
  end_date?: string;
  metrics?: string[];
  group_by?: "day" | "week" | "month";
}

export interface CampaignAnalyticsParams extends AnalyticsParams {
  campaign_ids?: string[];
  platforms?: string[];
  statuses?: Campaign["status"][];
}

// AI Content types
export interface AIContentOptions {
  tone?: "professional" | "casual" | "friendly" | "urgent";
  length?: "short" | "medium" | "long";
  platform?: string;
  keywords?: string[];
}

// WebSocket message types
export interface WebSocketMessagePayload {
  campaign_metrics?: {
    campaign_id: string;
    metrics: Record<string, number>;
    timestamp: string;
  };
  campaign_status?: {
    campaign_id: string;
    status: Campaign["status"];
    reason?: string;
  };
  agent_status?: {
    agent_id: string;
    status: "idle" | "working" | "error";
    current_task?: string;
  };
  notification?: {
    id: string;
    title: string;
    message: string;
    type: "info" | "warning" | "error" | "success";
    timestamp: string;
  };
  [key: string]: unknown;
}

// Agent command types
export interface AgentCommandParams {
  action?: string;
  target_id?: string;
  config?: Record<string, unknown>;
  priority?: "low" | "medium" | "high";
}

// Auth types
export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData extends LoginCredentials {
  name: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token?: string;
  token_type: string;
  expires_in?: number;
}

// Request queue types
export interface QueuedRequest {
  id: string;
  request: () => Promise<unknown>;
  timestamp: number;
}

// Law Firm Management Types
export type FirmSize = "solo" | "small" | "medium" | "large" | "enterprise";
export type PracticeArea =
  | "personal_injury"
  | "family_law"
  | "criminal_defense"
  | "corporate"
  | "real_estate"
  | "estate_planning"
  | "immigration"
  | "employment"
  | "bankruptcy"
  | "intellectual_property"
  | "litigation"
  | "tax_law"
  | "environmental"
  | "healthcare"
  | "insurance_defense"
  | "workers_compensation"
  | "medical_malpractice"
  | "class_action"
  | "appeals"
  | "other";

export type MatterStatus =
  | "prospective"
  | "active"
  | "pending"
  | "on_hold"
  | "closed_won"
  | "closed_lost"
  | "dismissed"
  | "settled"
  | "referred_out"
  | "declined";

export type UserRole =
  | "managing_partner"
  | "partner"
  | "senior_associate"
  | "associate"
  | "of_counsel"
  | "paralegal"
  | "legal_assistant"
  | "secretary"
  | "office_manager"
  | "it_admin"
  | "billing_admin"
  | "marketing_admin"
  | "receptionist"
  | "intern";

export type ClientType =
  | "individual"
  | "business"
  | "government"
  | "non_profit"
  | "insurance_company"
  | "corporation"
  | "partnership"
  | "llc"
  | "trust"
  | "estate";

export type LeadSource =
  | "referral_attorney"
  | "referral_client"
  | "website"
  | "google_ads"
  | "facebook_ads"
  | "seo"
  | "local_seo"
  | "directory"
  | "yellow_pages"
  | "television"
  | "radio"
  | "print"
  | "billboard"
  | "networking"
  | "cold_call"
  | "walk_in"
  | "repeat_client"
  | "other";

export type BillingType =
  | "hourly"
  | "flat_fee"
  | "contingency"
  | "retainer"
  | "hybrid"
  | "pro_bono"
  | "subscription";

export type AgentStatus =
  | "idle"
  | "working"
  | "error"
  | "paused"
  | "optimizing";
export type ClientHealthStatus = "excellent" | "good" | "at_risk" | "churned";
export type CampaignStatus =
  | "draft"
  | "active"
  | "paused"
  | "completed"
  | "archived";

export interface LawFirm {
  id: string;
  name: string;
  legal_name: string;
  size: FirmSize;
  practice_areas: PracticeArea[];
  phone?: string;
  email?: string;
  website?: string;
  subscription_tier: string;
  marketing_budget?: number;
  preferred_lead_sources?: LeadSource[];
  is_active: boolean;
  created_at: string;
  updated_at: string;

  // Calculated fields
  total_matters?: number;
  active_matters?: number;
  monthly_revenue?: number;
  roi?: number;
  health_score?: number;
  health_status?: ClientHealthStatus;

  // Relationships
  locations?: FirmLocation[];
  users?: FirmUser[];
  campaigns?: LegalCampaign[];
  matters?: Matter[];
}

export interface FirmLocation {
  id: string;
  firm_id: string;
  name: string;
  is_primary: boolean;
  address_line1: string;
  address_line2?: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  phone?: string;
  email?: string;
  practice_areas?: PracticeArea[];
  is_active: boolean;
}

export interface FirmUser {
  id: string;
  firm_id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: UserRole;
  practice_areas?: PracticeArea[];
  is_attorney: boolean;
  is_active: boolean;
  can_manage_campaigns: boolean;
  can_view_analytics: boolean;
  hire_date?: string;
  hourly_rate?: number;
  last_login?: string;
}

export interface LegalClient {
  id: string;
  firm_id: string;
  client_number: string;
  client_type: ClientType;
  first_name?: string;
  last_name?: string;
  business_name?: string;
  email?: string;
  phone?: string;
  lead_source?: LeadSource;
  campaign_id?: string;
  lead_created_date?: string;
  estimated_case_value?: number;
  is_active: boolean;
  created_at: string;

  // Calculated fields
  total_matters?: number;
  lifetime_value?: number;
  acquisition_cost?: number;
}

export interface Matter {
  id: string;
  firm_id: string;
  client_id: string;
  matter_number: string;
  matter_name: string;
  practice_area: PracticeArea;
  status: MatterStatus;
  opened_date: string;
  closed_date?: string;
  estimated_value?: number;
  actual_value?: number;
  billing_type: BillingType;
  settlement_amount?: number;
  fees_collected?: number;
  costs_incurred?: number;
  lead_source?: LeadSource;
  campaign_id?: string;
  created_at: string;

  // Calculated fields
  days_open?: number;
  profitability?: number;
  time_spent?: number;
}

export interface LegalCampaign {
  id: string;
  firm_id: string;
  name: string;
  description?: string;
  campaign_type: string;
  practice_areas: PracticeArea[];
  status: CampaignStatus;
  start_date?: string;
  end_date?: string;
  total_budget?: number;
  daily_budget?: number;
  spent_amount: number;

  // Performance metrics
  impressions: number;
  clicks: number;
  leads_generated: number;
  consultations_scheduled: number;
  clients_retained: number;
  cases_signed: number;
  total_case_value: number;
  average_case_value: number;
  cost_per_case?: number;

  // Platform data
  google_ads_campaign_id?: string;
  facebook_campaign_id?: string;

  created_at: string;
  updated_at: string;
}

export interface AgentMetrics {
  id: string;
  name: string;
  type: string;
  status: AgentStatus;
  firm_id?: string;
  campaign_ids: string[];

  // Performance
  tasks_completed: number;
  success_rate: number;
  average_response_time: number;
  errors_count: number;

  // Resource usage
  cpu_usage: number;
  memory_usage: number;
  api_calls_count: number;

  last_activity: string;
  uptime: number;

  // Current task
  current_task?: string;
  estimated_completion?: string;
}

export interface TaskAssignment {
  id: string;
  firm_id: string;
  assigned_to_id: string;
  assigned_by_id: string;
  title: string;
  description: string;
  priority: "low" | "medium" | "high" | "urgent";
  status: "pending" | "in_progress" | "completed" | "cancelled";
  due_date?: string;
  matter_id?: string;
  client_id?: string;
  created_at: string;
  updated_at: string;
}

export interface BusinessMetrics {
  total_revenue: number;
  monthly_recurring_revenue: number;
  customer_acquisition_cost: number;
  customer_lifetime_value: number;
  churn_rate: number;
  net_promoter_score?: number;

  // Law firm specific
  average_case_value: number;
  case_win_rate: number;
  time_to_resolution: number;
  billable_hour_utilization: number;

  // Marketing performance
  marketing_roi: number;
  cost_per_lead: number;
  lead_conversion_rate: number;
  campaign_performance: CampaignMetrics[];
}

export interface CampaignMetrics {
  campaign_id: string;
  campaign_name: string;
  practice_area: PracticeArea;
  leads: number;
  conversions: number;
  revenue: number;
  roi: number;
  cost_per_acquisition: number;
}

export interface NotificationAlert {
  id: string;
  firm_id: string;
  type: "info" | "warning" | "error" | "success";
  priority: "low" | "medium" | "high";
  title: string;
  message: string;
  action_required: boolean;
  action_url?: string;
  read: boolean;
  created_at: string;
  expires_at?: string;
}

// Dashboard filter and search types
export interface FirmFilters {
  size?: FirmSize[];
  practice_areas?: PracticeArea[];
  health_status?: ClientHealthStatus[];
  subscription_tier?: string[];
  location_state?: string[];
  search?: string;
}

export interface DashboardMetrics {
  total_firms: number;
  active_firms: number;
  total_revenue: number;
  monthly_growth: number;
  average_roi: number;
  total_agents: number;
  active_agents: number;
  agent_utilization: number;

  // Recent activity
  new_matters_today: number;
  new_leads_today: number;
  campaigns_needing_attention: number;
  firms_at_risk: number;
}
