"use client";

import { useState, useEffect } from "react";
import {
  TrendingUp,
  TrendingDown,
  Users,
  Building,
  Bot,
  DollarSign,
  AlertCircle,
  CheckCircle,
  Clock,
  Activity,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import type {
  DashboardMetrics,
  LawFirm,
  AgentMetrics,
  NotificationAlert,
} from "@/types";

// Mock data - in real app this would come from API
const mockMetrics: DashboardMetrics = {
  total_firms: 127,
  active_firms: 115,
  total_revenue: 2847350,
  monthly_growth: 12.5,
  average_roi: 4.2,
  total_agents: 52,
  active_agents: 48,
  agent_utilization: 87.3,
  new_matters_today: 23,
  new_leads_today: 45,
  campaigns_needing_attention: 8,
  firms_at_risk: 3,
};

const mockRecentFirms: LawFirm[] = [
  {
    id: "1",
    name: "Smith & Associates",
    legal_name: "Smith & Associates Law Firm LLC",
    size: "medium",
    practice_areas: ["personal_injury", "workers_compensation"],
    subscription_tier: "premium",
    is_active: true,
    created_at: "2024-01-15T10:30:00Z",
    updated_at: "2024-02-28T14:22:00Z",
    health_status: "excellent",
    monthly_revenue: 125000,
    roi: 5.2,
    active_matters: 42,
    health_score: 94,
  },
  {
    id: "2",
    name: "Johnson Legal Group",
    legal_name: "Johnson Legal Group PC",
    size: "large",
    practice_areas: ["family_law", "estate_planning", "real_estate"],
    subscription_tier: "enterprise",
    is_active: true,
    created_at: "2023-11-20T09:15:00Z",
    updated_at: "2024-02-27T16:45:00Z",
    health_status: "good",
    monthly_revenue: 89000,
    roi: 3.8,
    active_matters: 67,
    health_score: 82,
  },
  {
    id: "3",
    name: "Davis Criminal Defense",
    legal_name: "Davis Criminal Defense Law Office",
    size: "small",
    practice_areas: ["criminal_defense"],
    subscription_tier: "basic",
    is_active: true,
    created_at: "2024-02-01T08:45:00Z",
    updated_at: "2024-02-28T12:30:00Z",
    health_status: "at_risk",
    monthly_revenue: 34000,
    roi: 2.1,
    active_matters: 18,
    health_score: 65,
  },
];

const mockAlerts: NotificationAlert[] = [
  {
    id: "1",
    firm_id: "3",
    type: "warning",
    priority: "high",
    title: "Davis Criminal Defense - Low ROI",
    message: "ROI has dropped to 2.1x, down 30% from last month",
    action_required: true,
    action_url: "/team/firms/3",
    read: false,
    created_at: "2024-02-28T10:15:00Z",
  },
  {
    id: "2",
    firm_id: "1",
    type: "success",
    priority: "medium",
    title: "Smith & Associates - Campaign Success",
    message: "Personal injury campaign exceeded targets by 40%",
    action_required: false,
    read: false,
    created_at: "2024-02-28T08:30:00Z",
  },
  {
    id: "3",
    firm_id: "2",
    type: "info",
    priority: "low",
    title: "Johnson Legal Group - New Integration",
    message: "Successfully connected with new CRM system",
    action_required: false,
    read: true,
    created_at: "2024-02-27T16:20:00Z",
  },
];

export default function TeamDashboard() {
  const [metrics] = useState<DashboardMetrics>(mockMetrics);
  const [recentFirms] = useState<LawFirm[]>(mockRecentFirms);
  const [alerts] = useState<NotificationAlert[]>(mockAlerts);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Simulate loading
    const timer = setTimeout(() => setLoading(false), 1000);
    return () => clearTimeout(timer);
  }, []);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 0,
    }).format(amount);
  };

  const formatPercentage = (value: number) => {
    return `${value.toFixed(1)}%`;
  };

  const getHealthStatusColor = (status: string) => {
    switch (status) {
      case "excellent":
        return "text-green-600 bg-green-50";
      case "good":
        return "text-blue-600 bg-blue-50";
      case "at_risk":
        return "text-yellow-600 bg-yellow-50";
      case "churned":
        return "text-red-600 bg-red-50";
      default:
        return "text-gray-600 bg-gray-50";
    }
  };

  const getAlertIcon = (type: string) => {
    switch (type) {
      case "error":
        return <AlertCircle className="w-4 h-4 text-red-500" />;
      case "warning":
        return <AlertCircle className="w-4 h-4 text-yellow-500" />;
      case "success":
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      default:
        return <Activity className="w-4 h-4 text-blue-500" />;
    }
  };

  if (loading) {
    return (
      <div className="p-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="bg-white p-6 rounded-lg shadow-sm">
                <div className="h-4 bg-gray-200 rounded w-3/4 mb-4"></div>
                <div className="h-8 bg-gray-200 rounded w-1/2 mb-2"></div>
                <div className="h-3 bg-gray-200 rounded w-1/3"></div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Team Dashboard</h1>
        <p className="text-gray-600 mt-2">
          Comprehensive overview of law firm client management and AI agent
          performance
        </p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Revenue</p>
              <p className="text-2xl font-bold text-gray-900">
                {formatCurrency(metrics.total_revenue)}
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <DollarSign className="w-6 h-6 text-green-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">
              +{formatPercentage(metrics.monthly_growth)} from last month
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">
                Active Law Firms
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {metrics.active_firms}
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <Building className="w-6 h-6 text-blue-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">
              {metrics.total_firms} total firms
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">AI Agents</p>
              <p className="text-2xl font-bold text-gray-900">
                {metrics.active_agents}
              </p>
            </div>
            <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
              <Bot className="w-6 h-6 text-purple-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">
              {formatPercentage(metrics.agent_utilization)} utilization
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Average ROI</p>
              <p className="text-2xl font-bold text-gray-900">
                {metrics.average_roi}x
              </p>
            </div>
            <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-orange-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">Across all campaigns</span>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Activity */}
        <Card className="p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-gray-900">
              Recent Activity
            </h2>
            <Clock className="w-5 h-5 text-gray-400" />
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-600" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    New Matters Today
                  </p>
                  <p className="text-xs text-gray-500">23 new cases opened</p>
                </div>
              </div>
              <span className="text-lg font-bold text-green-600">+23</span>
            </div>

            <div className="flex items-center justify-between p-3 bg-blue-50 rounded-lg">
              <div className="flex items-center space-x-3">
                <Users className="w-5 h-5 text-blue-600" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    New Leads Today
                  </p>
                  <p className="text-xs text-gray-500">45 potential clients</p>
                </div>
              </div>
              <span className="text-lg font-bold text-blue-600">+45</span>
            </div>

            <div className="flex items-center justify-between p-3 bg-yellow-50 rounded-lg">
              <div className="flex items-center space-x-3">
                <AlertCircle className="w-5 h-5 text-yellow-600" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    Campaigns Need Attention
                  </p>
                  <p className="text-xs text-gray-500">
                    8 campaigns underperforming
                  </p>
                </div>
              </div>
              <span className="text-lg font-bold text-yellow-600">8</span>
            </div>
          </div>
        </Card>

        {/* Recent Law Firms */}
        <Card className="p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-gray-900">
              Top Performing Firms
            </h2>
            <Building className="w-5 h-5 text-gray-400" />
          </div>
          <div className="space-y-4">
            {recentFirms.map((firm) => (
              <div
                key={firm.id}
                className="flex items-center justify-between p-3 border border-gray-200 rounded-lg hover:bg-gray-50 cursor-pointer"
              >
                <div className="flex items-center space-x-3">
                  <div className="flex-shrink-0">
                    <div
                      className={`w-3 h-3 rounded-full ${
                        firm.health_status === "excellent"
                          ? "bg-green-500"
                          : firm.health_status === "good"
                            ? "bg-blue-500"
                            : firm.health_status === "at_risk"
                              ? "bg-yellow-500"
                              : "bg-red-500"
                      }`}
                    />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-900">
                      {firm.name}
                    </p>
                    <p className="text-xs text-gray-500">
                      {firm.active_matters} active matters •{" "}
                      {formatCurrency(firm.monthly_revenue || 0)}/month
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <span
                    className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getHealthStatusColor(firm.health_status || "good")}`}
                  >
                    {firm.health_status}
                  </span>
                  <p className="text-xs text-gray-500 mt-1">{firm.roi}x ROI</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Alerts */}
      <Card className="p-6 mt-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900">Recent Alerts</h2>
          <AlertCircle className="w-5 h-5 text-gray-400" />
        </div>
        <div className="space-y-3">
          {alerts.slice(0, 5).map((alert) => (
            <div
              key={alert.id}
              className={`flex items-center space-x-3 p-3 rounded-lg border ${
                alert.read
                  ? "bg-gray-50 border-gray-200"
                  : "bg-white border-blue-200"
              } hover:bg-gray-50 cursor-pointer`}
            >
              {getAlertIcon(alert.type)}
              <div className="flex-1">
                <p
                  className={`text-sm font-medium ${alert.read ? "text-gray-600" : "text-gray-900"}`}
                >
                  {alert.title}
                </p>
                <p className="text-xs text-gray-500">{alert.message}</p>
              </div>
              <div className="text-xs text-gray-400">
                {new Date(alert.created_at).toLocaleDateString()}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
