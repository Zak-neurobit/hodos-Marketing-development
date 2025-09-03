"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Building,
  Users,
  DollarSign,
  TrendingUp,
  Phone,
  Mail,
  Globe,
  MapPin,
  FileText,
  BarChart3,
  Bot,
  AlertCircle,
  CheckCircle,
  Clock,
  Edit,
  Settings,
  Activity,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import type {
  LawFirm,
  Matter,
  LegalCampaign,
  AgentMetrics,
  PracticeArea,
  ClientHealthStatus,
} from "@/types";

// Mock data for the individual firm
const mockFirm: LawFirm = {
  id: "1",
  name: "Smith & Associates",
  legal_name: "Smith & Associates Law Firm LLC",
  size: "medium",
  practice_areas: ["personal_injury", "workers_compensation"],
  phone: "(555) 123-4567",
  email: "contact@smithlaw.com",
  website: "https://smithlaw.com",
  subscription_tier: "premium",
  marketing_budget: 25000,
  is_active: true,
  created_at: "2024-01-15T10:30:00Z",
  updated_at: "2024-02-28T14:22:00Z",
  health_status: "excellent",
  monthly_revenue: 125000,
  roi: 5.2,
  active_matters: 42,
  total_matters: 156,
  health_score: 94,
  locations: [
    {
      id: "1",
      firm_id: "1",
      name: "Main Office",
      is_primary: true,
      address_line1: "123 Legal Street",
      city: "New York",
      state: "NY",
      postal_code: "10001",
      country: "United States",
      phone: "(555) 123-4567",
      email: "contact@smithlaw.com",
      is_active: true,
    },
  ],
  users: [
    {
      id: "1",
      firm_id: "1",
      email: "john.smith@smithlaw.com",
      first_name: "John",
      last_name: "Smith",
      role: "managing_partner",
      practice_areas: ["personal_injury", "workers_compensation"],
      is_attorney: true,
      is_active: true,
      can_manage_campaigns: true,
      can_view_analytics: true,
      hire_date: "2010-01-15",
      hourly_rate: 450,
      last_login: "2024-02-28T09:30:00Z",
    },
    {
      id: "2",
      firm_id: "1",
      email: "sarah.jones@smithlaw.com",
      first_name: "Sarah",
      last_name: "Jones",
      role: "senior_associate",
      practice_areas: ["personal_injury"],
      is_attorney: true,
      is_active: true,
      can_manage_campaigns: false,
      can_view_analytics: true,
      hire_date: "2018-06-01",
      hourly_rate: 325,
      last_login: "2024-02-27T16:45:00Z",
    },
  ],
};

const mockMatters: Matter[] = [
  {
    id: "1",
    firm_id: "1",
    client_id: "1",
    matter_number: "SM-2024-001",
    matter_name: "Johnson v. ABC Construction",
    practice_area: "personal_injury",
    status: "active",
    opened_date: "2024-01-20",
    estimated_value: 150000,
    billing_type: "contingency",
    lead_source: "google_ads",
    campaign_id: "1",
    created_at: "2024-01-20T10:00:00Z",
    days_open: 39,
    profitability: 85000,
    time_spent: 45.5,
  },
  {
    id: "2",
    firm_id: "1",
    client_id: "2",
    matter_number: "SM-2024-002",
    matter_name: "Workers Comp - Martinez Case",
    practice_area: "workers_compensation",
    status: "pending",
    opened_date: "2024-02-15",
    estimated_value: 75000,
    billing_type: "contingency",
    lead_source: "referral_attorney",
    created_at: "2024-02-15T14:30:00Z",
    days_open: 13,
    profitability: 42000,
    time_spent: 28.0,
  },
  {
    id: "3",
    firm_id: "1",
    client_id: "3",
    matter_number: "SM-2023-045",
    matter_name: "Personal Injury Settlement",
    practice_area: "personal_injury",
    status: "closed_won",
    opened_date: "2023-08-10",
    closed_date: "2024-01-15",
    estimated_value: 200000,
    actual_value: 185000,
    settlement_amount: 185000,
    fees_collected: 61000,
    billing_type: "contingency",
    lead_source: "facebook_ads",
    campaign_id: "1",
    created_at: "2023-08-10T11:20:00Z",
    profitability: 61000,
    time_spent: 89.5,
  },
];

const mockCampaigns: LegalCampaign[] = [
  {
    id: "1",
    firm_id: "1",
    name: "Personal Injury Lead Gen Q1 2024",
    campaign_type: "Google Ads",
    practice_areas: ["personal_injury"],
    status: "active",
    start_date: "2024-01-01",
    total_budget: 15000,
    daily_budget: 250,
    spent_amount: 8450,
    impressions: 125840,
    clicks: 3892,
    leads_generated: 89,
    consultations_scheduled: 34,
    clients_retained: 12,
    cases_signed: 8,
    total_case_value: 1200000,
    average_case_value: 150000,
    cost_per_case: 1056.25,
    created_at: "2024-01-01T00:00:00Z",
    updated_at: "2024-02-28T12:00:00Z",
  },
  {
    id: "2",
    firm_id: "1",
    name: "Workers Comp Facebook Campaign",
    campaign_type: "Facebook Ads",
    practice_areas: ["workers_compensation"],
    status: "active",
    start_date: "2024-02-01",
    total_budget: 8000,
    daily_budget: 150,
    spent_amount: 3800,
    impressions: 67300,
    clicks: 1456,
    leads_generated: 45,
    consultations_scheduled: 18,
    clients_retained: 7,
    cases_signed: 5,
    total_case_value: 375000,
    average_case_value: 75000,
    cost_per_case: 760,
    created_at: "2024-02-01T00:00:00Z",
    updated_at: "2024-02-28T12:00:00Z",
  },
];

const mockAgents: AgentMetrics[] = [
  {
    id: "1",
    name: "Personal Injury SEO Agent",
    type: "SEO Optimizer",
    status: "working",
    firm_id: "1",
    campaign_ids: ["1"],
    tasks_completed: 234,
    success_rate: 92.5,
    average_response_time: 1.2,
    errors_count: 3,
    cpu_usage: 45,
    memory_usage: 67,
    api_calls_count: 1523,
    last_activity: "2024-02-28T10:45:00Z",
    uptime: 99.8,
    current_task: "Optimizing landing page conversion rates",
    estimated_completion: "2024-02-28T11:30:00Z",
  },
  {
    id: "2",
    name: "Lead Qualification Bot",
    type: "Lead Processor",
    status: "idle",
    firm_id: "1",
    campaign_ids: ["1", "2"],
    tasks_completed: 89,
    success_rate: 88.7,
    average_response_time: 0.8,
    errors_count: 1,
    cpu_usage: 23,
    memory_usage: 34,
    api_calls_count: 892,
    last_activity: "2024-02-28T09:15:00Z",
    uptime: 99.2,
  },
];

const practiceAreaLabels: Record<PracticeArea, string> = {
  personal_injury: "Personal Injury",
  family_law: "Family Law",
  criminal_defense: "Criminal Defense",
  corporate: "Corporate",
  real_estate: "Real Estate",
  estate_planning: "Estate Planning",
  immigration: "Immigration",
  employment: "Employment",
  bankruptcy: "Bankruptcy",
  intellectual_property: "Intellectual Property",
  litigation: "Litigation",
  tax_law: "Tax Law",
  environmental: "Environmental",
  healthcare: "Healthcare",
  insurance_defense: "Insurance Defense",
  workers_compensation: "Workers Compensation",
  medical_malpractice: "Medical Malpractice",
  class_action: "Class Action",
  appeals: "Appeals",
  other: "Other",
};

export default function FirmDetailsPage() {
  const params = useParams();
  const firmId = params.id as string;

  const [firm, setFirm] = useState<LawFirm | null>(null);
  const [matters, setMatters] = useState<Matter[]>([]);
  const [campaigns, setCampaigns] = useState<LegalCampaign[]>([]);
  const [agents, setAgents] = useState<AgentMetrics[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<
    "overview" | "matters" | "campaigns" | "team" | "agents"
  >("overview");

  useEffect(() => {
    // Simulate API loading
    const timer = setTimeout(() => {
      setFirm(mockFirm);
      setMatters(mockMatters);
      setCampaigns(mockCampaigns);
      setAgents(mockAgents);
      setLoading(false);
    }, 1000);

    return () => clearTimeout(timer);
  }, [firmId]);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 0,
    }).format(amount);
  };

  const getHealthStatusColor = (status: ClientHealthStatus) => {
    switch (status) {
      case "excellent":
        return "bg-green-100 text-green-800";
      case "good":
        return "bg-blue-100 text-blue-800";
      case "at_risk":
        return "bg-yellow-100 text-yellow-800";
      case "churned":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case "active":
        return "bg-green-100 text-green-800";
      case "pending":
        return "bg-yellow-100 text-yellow-800";
      case "closed_won":
        return "bg-blue-100 text-blue-800";
      case "closed_lost":
        return "bg-red-100 text-red-800";
      case "working":
        return "bg-blue-100 text-blue-800";
      case "idle":
        return "bg-gray-100 text-gray-800";
      case "error":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  if (loading) {
    return (
      <div className="p-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/3 mb-6"></div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="bg-white p-6 rounded-lg shadow-sm">
                <div className="h-6 bg-gray-200 rounded w-3/4 mb-4"></div>
                <div className="h-8 bg-gray-200 rounded w-1/2 mb-2"></div>
                <div className="h-4 bg-gray-200 rounded w-2/3"></div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (!firm) {
    return (
      <div className="p-6">
        <div className="text-center py-12">
          <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            Firm not found
          </h3>
          <p className="text-gray-600 mb-4">
            The requested law firm could not be found.
          </p>
          <Link
            href="/team/firms"
            className="text-blue-600 hover:text-blue-700"
          >
            Back to Law Firms
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center space-x-4">
          <Link
            href="/team/firms"
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="flex items-center space-x-3 mb-2">
              <h1 className="text-3xl font-bold text-gray-900">{firm.name}</h1>
              <Badge
                className={`${getHealthStatusColor(firm.health_status || "good")}`}
              >
                {firm.health_status || "good"}
              </Badge>
            </div>
            <p className="text-gray-600">{firm.legal_name}</p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button className="flex items-center px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50">
            <Edit className="w-4 h-4 mr-2" />
            Edit
          </button>
          <button className="flex items-center px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50">
            <Settings className="w-4 h-4 mr-2" />
            Settings
          </button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">
                Monthly Revenue
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {formatCurrency(firm.monthly_revenue || 0)}
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <DollarSign className="w-6 h-6 text-green-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">
              +12.5% from last month
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">ROI</p>
              <p className="text-2xl font-bold text-gray-900">
                {firm.roi || 0}x
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-blue-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">
              Above industry average
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">
                Active Matters
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {firm.active_matters}
              </p>
            </div>
            <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
              <FileText className="w-6 h-6 text-purple-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">
              {firm.total_matters} total matters
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Health Score</p>
              <p className="text-2xl font-bold text-gray-900">
                {firm.health_score}/100
              </p>
            </div>
            <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
              <Activity className="w-6 h-6 text-orange-600" />
            </div>
          </div>
          <div className="mt-4">
            <Progress value={firm.health_score} className="h-2" />
          </div>
        </Card>
      </div>

      {/* Navigation Tabs */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="-mb-px flex space-x-8">
          {[
            { id: "overview", label: "Overview", icon: Building },
            { id: "matters", label: "Matters", icon: FileText },
            { id: "campaigns", label: "Campaigns", icon: BarChart3 },
            { id: "team", label: "Team", icon: Users },
            { id: "agents", label: "AI Agents", icon: Bot },
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() =>
                  setActiveTab(
                    tab.id as
                      | "overview"
                      | "matters"
                      | "campaigns"
                      | "team"
                      | "agents",
                  )
                }
                className={`flex items-center space-x-2 py-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab.id
                    ? "border-blue-500 text-blue-600"
                    : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === "overview" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Firm Information */}
          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Firm Information
            </h3>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium text-gray-500">
                  Practice Areas
                </label>
                <div className="flex flex-wrap gap-2 mt-1">
                  {firm.practice_areas.map((area) => (
                    <Badge key={area} variant="outline">
                      {practiceAreaLabels[area]}
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <label className="text-sm font-medium text-gray-500">
                  Contact Information
                </label>
                <div className="space-y-2 mt-1">
                  {firm.phone && (
                    <div className="flex items-center space-x-2 text-sm text-gray-900">
                      <Phone className="w-4 h-4 text-gray-400" />
                      <span>{firm.phone}</span>
                    </div>
                  )}
                  {firm.email && (
                    <div className="flex items-center space-x-2 text-sm text-gray-900">
                      <Mail className="w-4 h-4 text-gray-400" />
                      <span>{firm.email}</span>
                    </div>
                  )}
                  {firm.website && (
                    <div className="flex items-center space-x-2 text-sm">
                      <Globe className="w-4 h-4 text-gray-400" />
                      <a
                        href={firm.website}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-600 hover:text-blue-700"
                      >
                        {firm.website}
                      </a>
                    </div>
                  )}
                </div>
              </div>

              {firm.locations && firm.locations[0] && (
                <div>
                  <label className="text-sm font-medium text-gray-500">
                    Primary Location
                  </label>
                  <div className="flex items-start space-x-2 mt-1 text-sm text-gray-900">
                    <MapPin className="w-4 h-4 text-gray-400 mt-0.5" />
                    <div>
                      <div>{firm.locations[0].address_line1}</div>
                      <div>
                        {firm.locations[0].city}, {firm.locations[0].state}{" "}
                        {firm.locations[0].postal_code}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              <div>
                <label className="text-sm font-medium text-gray-500">
                  Subscription
                </label>
                <div className="mt-1">
                  <Badge className="capitalize">{firm.subscription_tier}</Badge>
                </div>
              </div>
            </div>
          </Card>

          {/* Recent Activity */}
          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Recent Activity
            </h3>
            <div className="space-y-4">
              <div className="flex items-center space-x-3 p-3 bg-green-50 rounded-lg">
                <CheckCircle className="w-5 h-5 text-green-600" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    New case signed
                  </p>
                  <p className="text-xs text-gray-500">
                    Johnson v. ABC Construction - 2 hours ago
                  </p>
                </div>
              </div>

              <div className="flex items-center space-x-3 p-3 bg-blue-50 rounded-lg">
                <Activity className="w-5 h-5 text-blue-600" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    Campaign performance update
                  </p>
                  <p className="text-xs text-gray-500">
                    Personal Injury campaign exceeded targets - 4 hours ago
                  </p>
                </div>
              </div>

              <div className="flex items-center space-x-3 p-3 bg-yellow-50 rounded-lg">
                <Clock className="w-5 h-5 text-yellow-600" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    Consultation scheduled
                  </p>
                  <p className="text-xs text-gray-500">
                    Martinez workers comp case - 1 day ago
                  </p>
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {activeTab === "matters" && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">
              Matters ({matters.length})
            </h3>
            <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">
              New Matter
            </button>
          </div>

          <div className="grid gap-4">
            {matters.map((matter) => (
              <Card
                key={matter.id}
                className="p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3 mb-2">
                      <h4 className="font-semibold text-gray-900">
                        {matter.matter_name}
                      </h4>
                      <Badge className={getStatusColor(matter.status)}>
                        {matter.status.replace("_", " ")}
                      </Badge>
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm text-gray-600">
                      <div>
                        <span className="font-medium">Matter #:</span>{" "}
                        {matter.matter_number}
                      </div>
                      <div>
                        <span className="font-medium">Practice Area:</span>{" "}
                        {practiceAreaLabels[matter.practice_area]}
                      </div>
                      <div>
                        <span className="font-medium">Est. Value:</span>{" "}
                        {formatCurrency(matter.estimated_value || 0)}
                      </div>
                      <div>
                        <span className="font-medium">Days Open:</span>{" "}
                        {matter.days_open} days
                      </div>
                    </div>
                  </div>

                  <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">
                    View Details
                  </button>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {activeTab === "campaigns" && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">
              Marketing Campaigns ({campaigns.length})
            </h3>
            <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">
              New Campaign
            </button>
          </div>

          <div className="grid gap-6">
            {campaigns.map((campaign) => (
              <Card key={campaign.id} className="p-6">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h4 className="text-lg font-semibold text-gray-900 mb-2">
                      {campaign.name}
                    </h4>
                    <div className="flex items-center space-x-4 text-sm text-gray-600">
                      <span>{campaign.campaign_type}</span>
                      <Badge className={getStatusColor(campaign.status)}>
                        {campaign.status}
                      </Badge>
                      <span>
                        {practiceAreaLabels[campaign.practice_areas[0]]}
                      </span>
                    </div>
                  </div>
                  <button className="text-blue-600 hover:text-blue-700 text-sm font-medium">
                    View Details
                  </button>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                  <div>
                    <p className="text-sm text-gray-500">Spend / Budget</p>
                    <p className="text-lg font-semibold">
                      {formatCurrency(campaign.spent_amount)} /{" "}
                      {formatCurrency(campaign.total_budget || 0)}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Leads Generated</p>
                    <p className="text-lg font-semibold">
                      {campaign.leads_generated}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Cases Signed</p>
                    <p className="text-lg font-semibold">
                      {campaign.cases_signed}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Total Case Value</p>
                    <p className="text-lg font-semibold">
                      {formatCurrency(campaign.total_case_value)}
                    </p>
                  </div>
                </div>

                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-blue-600 h-2 rounded-full"
                    style={{
                      width: `${(campaign.spent_amount / (campaign.total_budget || 1)) * 100}%`,
                    }}
                  />
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {activeTab === "team" && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">
              Team Members ({firm.users?.length || 0})
            </h3>
            <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">
              Add Member
            </button>
          </div>

          <div className="grid gap-4">
            {firm.users?.map((user) => (
              <Card key={user.id} className="p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
                      <span className="text-lg font-medium text-blue-600">
                        {user.first_name.charAt(0)}
                        {user.last_name.charAt(0)}
                      </span>
                    </div>

                    <div>
                      <h4 className="font-semibold text-gray-900">
                        {user.first_name} {user.last_name}
                      </h4>
                      <p className="text-sm text-gray-600 capitalize">
                        {user.role.replace("_", " ")}
                      </p>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {user.practice_areas?.map((area) => (
                          <Badge
                            key={area}
                            variant="outline"
                            className="text-xs"
                          >
                            {practiceAreaLabels[area]}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="text-right">
                    <p className="text-sm text-gray-500">Hourly Rate</p>
                    <p className="font-semibold">
                      {formatCurrency(user.hourly_rate || 0)}
                    </p>
                    <p className="text-xs text-gray-500">
                      Last login:{" "}
                      {user.last_login
                        ? new Date(user.last_login).toLocaleDateString()
                        : "Never"}
                    </p>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {activeTab === "agents" && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">
              AI Agents ({agents.length})
            </h3>
            <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">
              Configure Agents
            </button>
          </div>

          <div className="grid gap-6">
            {agents.map((agent) => (
              <Card key={agent.id} className="p-6">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h4 className="text-lg font-semibold text-gray-900 mb-1">
                      {agent.name}
                    </h4>
                    <p className="text-sm text-gray-600 mb-2">{agent.type}</p>
                    <div className="flex items-center space-x-3">
                      <Badge className={getStatusColor(agent.status)}>
                        {agent.status}
                      </Badge>
                      <span className="text-sm text-gray-500">
                        {agent.success_rate}% success rate
                      </span>
                    </div>
                  </div>

                  <div className="text-right">
                    <p className="text-sm text-gray-500">Uptime</p>
                    <p className="text-lg font-semibold">{agent.uptime}%</p>
                  </div>
                </div>

                {agent.current_task && (
                  <div className="mb-4 p-3 bg-blue-50 rounded-lg">
                    <p className="text-sm font-medium text-blue-900">
                      Current Task:
                    </p>
                    <p className="text-sm text-blue-800">
                      {agent.current_task}
                    </p>
                    {agent.estimated_completion && (
                      <p className="text-xs text-blue-600 mt-1">
                        Est. completion:{" "}
                        {new Date(
                          agent.estimated_completion,
                        ).toLocaleTimeString()}
                      </p>
                    )}
                  </div>
                )}

                <div className="grid grid-cols-3 gap-4 text-sm">
                  <div>
                    <p className="text-gray-500">Tasks Completed</p>
                    <p className="font-semibold">{agent.tasks_completed}</p>
                  </div>
                  <div>
                    <p className="text-gray-500">Avg Response</p>
                    <p className="font-semibold">
                      {agent.average_response_time}s
                    </p>
                  </div>
                  <div>
                    <p className="text-gray-500">API Calls</p>
                    <p className="font-semibold">
                      {agent.api_calls_count.toLocaleString()}
                    </p>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
