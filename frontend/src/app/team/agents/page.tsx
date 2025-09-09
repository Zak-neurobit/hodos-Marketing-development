"use client";

import { useState, useEffect } from "react";
import {
  Bot,
  Play,
  Pause,
  Square,
  Settings,
  TrendingUp,
  AlertCircle,
  Cpu,
  Database,
  Activity,
  BarChart3,
  RefreshCw,
  Filter,
  Search,
  MoreHorizontal,
  Plus,
  Download,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import type { AgentMetrics, AgentStatus, LawFirm } from "@/types";

// Extended mock data for comprehensive agent management
const mockAgents: AgentMetrics[] = [
  {
    id: "1",
    name: "Google Ads Optimizer",
    type: "PPC Management",
    status: "working",
    firm_id: "1",
    campaign_ids: ["1", "3"],
    tasks_completed: 1247,
    success_rate: 94.2,
    average_response_time: 0.8,
    errors_count: 12,
    cpu_usage: 67,
    memory_usage: 45,
    api_calls_count: 15420,
    last_activity: "2024-02-28T11:30:00Z",
    uptime: 99.7,
    current_task: "Optimizing keyword bids for Personal Injury campaign",
    estimated_completion: "2024-02-28T12:15:00Z",
  },
  {
    id: "2",
    name: "SEO Content Generator",
    type: "SEO Optimization",
    status: "idle",
    firm_id: "2",
    campaign_ids: ["2"],
    tasks_completed: 892,
    success_rate: 91.8,
    average_response_time: 1.2,
    errors_count: 8,
    cpu_usage: 23,
    memory_usage: 31,
    api_calls_count: 8934,
    last_activity: "2024-02-28T10:45:00Z",
    uptime: 98.9,
  },
  {
    id: "3",
    name: "Lead Qualification Bot",
    type: "Lead Processing",
    status: "working",
    firm_id: "1",
    campaign_ids: ["1", "2", "4"],
    tasks_completed: 2341,
    success_rate: 88.5,
    average_response_time: 0.5,
    errors_count: 23,
    cpu_usage: 89,
    memory_usage: 72,
    api_calls_count: 23415,
    last_activity: "2024-02-28T11:45:00Z",
    uptime: 99.2,
    current_task: "Processing new leads from Facebook campaign",
    estimated_completion: "2024-02-28T12:00:00Z",
  },
  {
    id: "4",
    name: "Facebook Campaign Manager",
    type: "Social Media Ads",
    status: "error",
    firm_id: "3",
    campaign_ids: ["5"],
    tasks_completed: 456,
    success_rate: 76.3,
    average_response_time: 2.1,
    errors_count: 45,
    cpu_usage: 12,
    memory_usage: 18,
    api_calls_count: 4567,
    last_activity: "2024-02-28T09:30:00Z",
    uptime: 87.4,
    current_task: "Error: Facebook API rate limit exceeded",
  },
  {
    id: "5",
    name: "LSA Monitoring Agent",
    type: "Local Services Ads",
    status: "working",
    firm_id: "4",
    campaign_ids: ["6", "7"],
    tasks_completed: 678,
    success_rate: 96.1,
    average_response_time: 1.0,
    errors_count: 3,
    cpu_usage: 45,
    memory_usage: 38,
    api_calls_count: 6789,
    last_activity: "2024-02-28T11:50:00Z",
    uptime: 99.8,
    current_task: "Monitoring LSA performance and adjusting budget allocation",
  },
  {
    id: "6",
    name: "Email Marketing Automator",
    type: "Email Marketing",
    status: "paused",
    firm_id: "2",
    campaign_ids: ["8"],
    tasks_completed: 334,
    success_rate: 92.7,
    average_response_time: 0.9,
    errors_count: 5,
    cpu_usage: 0,
    memory_usage: 15,
    api_calls_count: 3456,
    last_activity: "2024-02-27T18:30:00Z",
    uptime: 95.4,
  },
];

const mockFirms: LawFirm[] = [
  {
    id: "1",
    name: "Smith & Associates",
    legal_name: "Smith & Associates Law Firm LLC",
    size: "medium",
    practice_areas: ["personal_injury"],
    subscription_tier: "premium",
    is_active: true,
    created_at: "2024-01-15T10:30:00Z",
    updated_at: "2024-02-28T14:22:00Z",
  },
  {
    id: "2",
    name: "Johnson Legal Group",
    legal_name: "Johnson Legal Group PC",
    size: "large",
    practice_areas: ["family_law"],
    subscription_tier: "enterprise",
    is_active: true,
    created_at: "2023-11-20T09:15:00Z",
    updated_at: "2024-02-27T16:45:00Z",
  },
];

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentMetrics[]>(mockAgents);
  const [firms] = useState<LawFirm[]>(mockFirms);
  const [loading, setLoading] = useState(true);
  const [selectedStatus, setSelectedStatus] = useState<string>("");
  const [selectedFirm, setSelectedFirm] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");

  useEffect(() => {
    // Simulate API loading
    const timer = setTimeout(() => setLoading(false), 800);
    return () => clearTimeout(timer);
  }, []);

  const filteredAgents = agents.filter((agent) => {
    if (selectedStatus && agent.status !== selectedStatus) return false;
    if (selectedFirm && agent.firm_id !== selectedFirm) return false;
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      if (
        !agent.name.toLowerCase().includes(query) &&
        !agent.type.toLowerCase().includes(query)
      ) {
        return false;
      }
    }
    return true;
  });

  const getStatusColor = (status: AgentStatus) => {
    switch (status) {
      case "working":
        return "bg-green-100 text-green-800";
      case "idle":
        return "bg-gray-100 text-gray-800";
      case "error":
        return "bg-red-100 text-red-800";
      case "paused":
        return "bg-yellow-100 text-yellow-800";
      case "optimizing":
        return "bg-blue-100 text-blue-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getStatusIcon = (status: AgentStatus) => {
    switch (status) {
      case "working":
        return <Play className="w-4 h-4" />;
      case "idle":
        return <Pause className="w-4 h-4" />;
      case "error":
        return <AlertCircle className="w-4 h-4" />;
      case "paused":
        return <Square className="w-4 h-4" />;
      case "optimizing":
        return <RefreshCw className="w-4 h-4 animate-spin" />;
      default:
        return <Bot className="w-4 h-4" />;
    }
  };

  const getPerformanceColor = (rate: number) => {
    if (rate >= 90) return "text-green-600";
    if (rate >= 80) return "text-yellow-600";
    return "text-red-600";
  };

  const handleAgentAction = (
    agentId: string,
    action: "start" | "pause" | "stop" | "restart",
  ) => {
    setAgents((prev) =>
      prev.map((agent) => {
        if (agent.id === agentId) {
          switch (action) {
            case "start":
              return { ...agent, status: "working" as AgentStatus };
            case "pause":
              return { ...agent, status: "paused" as AgentStatus };
            case "stop":
              return { ...agent, status: "idle" as AgentStatus };
            case "restart":
              return {
                ...agent,
                status: "optimizing" as AgentStatus,
                errors_count: 0,
              };
            default:
              return agent;
          }
        }
        return agent;
      }),
    );
  };

  const formatUptime = (uptime: number) => {
    return `${uptime.toFixed(1)}%`;
  };

  const AgentCard = ({ agent }: { agent: AgentMetrics }) => {
    const firmName =
      firms.find((f) => f.id === agent.firm_id)?.name || "Unknown Firm";

    return (
      <Card className="p-6 hover:shadow-lg transition-shadow">
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <Bot className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">{agent.name}</h3>
              <p className="text-sm text-gray-600">{agent.type}</p>
              <p className="text-xs text-gray-500">{firmName}</p>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            <Badge
              className={`${getStatusColor(agent.status)} flex items-center space-x-1`}
            >
              {getStatusIcon(agent.status)}
              <span>{agent.status}</span>
            </Badge>
            <button className="p-1 hover:bg-gray-100 rounded">
              <MoreHorizontal className="w-4 h-4 text-gray-400" />
            </button>
          </div>
        </div>

        {agent.current_task && (
          <div className="mb-4 p-3 bg-blue-50 rounded-lg">
            <p className="text-sm font-medium text-blue-900 mb-1">
              Current Task:
            </p>
            <p className="text-sm text-blue-800">{agent.current_task}</p>
            {agent.estimated_completion && (
              <p className="text-xs text-blue-600 mt-1">
                Est. completion:{" "}
                {new Date(agent.estimated_completion).toLocaleTimeString()}
              </p>
            )}
          </div>
        )}

        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <p className="text-xs text-gray-500">Success Rate</p>
            <p
              className={`text-lg font-semibold ${getPerformanceColor(agent.success_rate)}`}
            >
              {agent.success_rate.toFixed(1)}%
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500">Uptime</p>
            <p className="text-lg font-semibold text-gray-900">
              {formatUptime(agent.uptime)}
            </p>
          </div>
        </div>

        <div className="space-y-2 mb-4">
          <div className="flex items-center justify-between text-xs">
            <span className="text-gray-500">CPU Usage</span>
            <span className="text-gray-700">{agent.cpu_usage}%</span>
          </div>
          <Progress value={agent.cpu_usage} className="h-1" />

          <div className="flex items-center justify-between text-xs">
            <span className="text-gray-500">Memory Usage</span>
            <span className="text-gray-700">{agent.memory_usage}%</span>
          </div>
          <Progress value={agent.memory_usage} className="h-1" />
        </div>

        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-600">
            <span>{agent.tasks_completed} tasks completed</span>
            {agent.errors_count > 0 && (
              <span className="text-red-600 ml-2">
                • {agent.errors_count} errors
              </span>
            )}
          </div>

          <div className="flex space-x-1">
            {agent.status === "working" ? (
              <button
                onClick={() => handleAgentAction(agent.id, "pause")}
                className="p-1 hover:bg-gray-100 rounded text-yellow-600"
                title="Pause Agent"
              >
                <Pause className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={() => handleAgentAction(agent.id, "start")}
                className="p-1 hover:bg-gray-100 rounded text-green-600"
                title="Start Agent"
              >
                <Play className="w-4 h-4" />
              </button>
            )}

            <button
              onClick={() => handleAgentAction(agent.id, "restart")}
              className="p-1 hover:bg-gray-100 rounded text-blue-600"
              title="Restart Agent"
            >
              <RefreshCw className="w-4 h-4" />
            </button>

            <button
              onClick={() => handleAgentAction(agent.id, "stop")}
              className="p-1 hover:bg-gray-100 rounded text-red-600"
              title="Stop Agent"
            >
              <Square className="w-4 h-4" />
            </button>

            <button
              className="p-1 hover:bg-gray-100 rounded text-gray-600"
              title="Settings"
            >
              <Settings className="w-4 h-4" />
            </button>
          </div>
        </div>
      </Card>
    );
  };

  const AgentListItem = ({ agent }: { agent: AgentMetrics }) => {
    const firmName =
      firms.find((f) => f.id === agent.firm_id)?.name || "Unknown Firm";

    return (
      <Card className="p-4 hover:shadow-md transition-shadow">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4 flex-1">
            <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
              <Bot className="w-5 h-5 text-blue-600" />
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex items-center space-x-3 mb-1">
                <h4 className="font-semibold text-gray-900 truncate">
                  {agent.name}
                </h4>
                <Badge
                  className={`${getStatusColor(agent.status)} flex items-center space-x-1`}
                >
                  {getStatusIcon(agent.status)}
                  <span>{agent.status}</span>
                </Badge>
              </div>

              <div className="flex items-center space-x-4 text-sm text-gray-600">
                <span>{agent.type}</span>
                <span>•</span>
                <span>{firmName}</span>
                <span>•</span>
                <span>{agent.tasks_completed} tasks</span>
                <span>•</span>
                <span className={getPerformanceColor(agent.success_rate)}>
                  {agent.success_rate.toFixed(1)}% success
                </span>
              </div>

              {agent.current_task && (
                <p className="text-sm text-blue-600 mt-1 truncate">
                  {agent.current_task}
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center space-x-6">
            <div className="text-right">
              <p className="text-sm text-gray-500">Resource Usage</p>
              <div className="flex items-center space-x-2">
                <div className="flex items-center space-x-1">
                  <Cpu className="w-3 h-3 text-gray-400" />
                  <span className="text-sm">{agent.cpu_usage}%</span>
                </div>
                <div className="flex items-center space-x-1">
                  <Database className="w-3 h-3 text-gray-400" />
                  <span className="text-sm">{agent.memory_usage}%</span>
                </div>
              </div>
            </div>

            <div className="text-right">
              <p className="text-sm text-gray-500">Uptime</p>
              <p className="text-lg font-semibold">
                {formatUptime(agent.uptime)}
              </p>
            </div>

            <div className="flex items-center space-x-1">
              {agent.status === "working" ? (
                <button
                  onClick={() => handleAgentAction(agent.id, "pause")}
                  className="p-1 hover:bg-gray-100 rounded text-yellow-600"
                >
                  <Pause className="w-4 h-4" />
                </button>
              ) : (
                <button
                  onClick={() => handleAgentAction(agent.id, "start")}
                  className="p-1 hover:bg-gray-100 rounded text-green-600"
                >
                  <Play className="w-4 h-4" />
                </button>
              )}

              <button className="p-1 hover:bg-gray-100 rounded">
                <MoreHorizontal className="w-4 h-4 text-gray-400" />
              </button>
            </div>
          </div>
        </div>
      </Card>
    );
  };

  if (loading) {
    return (
      <div className="p-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-white p-6 rounded-lg shadow-sm">
                <div className="h-6 bg-gray-200 rounded w-3/4 mb-4"></div>
                <div className="h-4 bg-gray-200 rounded w-1/2 mb-4"></div>
                <div className="space-y-2">
                  <div className="h-3 bg-gray-200 rounded"></div>
                  <div className="h-3 bg-gray-200 rounded w-5/6"></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  const totalAgents = agents.length;
  const activeAgents = agents.filter((a) => a.status === "working").length;
  const errorAgents = agents.filter((a) => a.status === "error").length;
  const avgSuccessRate =
    agents.reduce((acc, agent) => acc + agent.success_rate, 0) / agents.length;

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">
            AI Agent Management
          </h1>
          <p className="text-gray-600 mt-2">
            Monitor and control {totalAgents} AI agents across all law firm
            clients
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button className="flex items-center px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50">
            <Download className="w-4 h-4 mr-2" />
            Export Report
          </button>
          <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center">
            <Plus className="w-4 h-4 mr-2" />
            Deploy Agent
          </button>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Agents</p>
              <p className="text-2xl font-bold text-gray-900">{totalAgents}</p>
            </div>
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <Bot className="w-6 h-6 text-blue-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">Across all law firms</span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Active Agents</p>
              <p className="text-2xl font-bold text-green-600">
                {activeAgents}
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <Activity className="w-6 h-6 text-green-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">
              {((activeAgents / totalAgents) * 100).toFixed(1)}% utilization
            </span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">
                Avg Success Rate
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {avgSuccessRate.toFixed(1)}%
              </p>
            </div>
            <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-orange-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">+2.3% from last week</span>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">
                Agents with Errors
              </p>
              <p className="text-2xl font-bold text-red-600">{errorAgents}</p>
            </div>
            <div className="w-12 h-12 bg-red-100 rounded-lg flex items-center justify-center">
              <AlertCircle className="w-6 h-6 text-red-600" />
            </div>
          </div>
          <div className="flex items-center mt-4">
            <span className="text-sm text-gray-600">
              Require immediate attention
            </span>
          </div>
        </Card>
      </div>

      {/* Filters and Search */}
      <div className="mb-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
            <input
              type="text"
              placeholder="Search agents by name or type..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <div className="flex items-center space-x-3">
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`flex items-center px-4 py-2 rounded-lg border transition-colors ${
                showFilters
                  ? "bg-blue-50 border-blue-300"
                  : "border-gray-300 hover:bg-gray-50"
              }`}
            >
              <Filter className="w-4 h-4 mr-2" />
              Filters
            </button>

            <div className="flex bg-gray-100 rounded-lg p-1">
              <button
                onClick={() => setViewMode("grid")}
                className={`p-2 rounded transition-colors ${
                  viewMode === "grid"
                    ? "bg-white shadow-sm"
                    : "hover:bg-gray-200"
                }`}
              >
                <BarChart3 className="w-4 h-4" />
              </button>
              <button
                onClick={() => setViewMode("list")}
                className={`p-2 rounded transition-colors ${
                  viewMode === "list"
                    ? "bg-white shadow-sm"
                    : "hover:bg-gray-200"
                }`}
              >
                <Activity className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        {showFilters && (
          <Card className="p-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Status
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={selectedStatus}
                  onChange={(e) => setSelectedStatus(e.target.value)}
                >
                  <option value="">All Statuses</option>
                  <option value="working">Working</option>
                  <option value="idle">Idle</option>
                  <option value="error">Error</option>
                  <option value="paused">Paused</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Law Firm
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={selectedFirm}
                  onChange={(e) => setSelectedFirm(e.target.value)}
                >
                  <option value="">All Firms</option>
                  {firms.map((firm) => (
                    <option key={firm.id} value={firm.id}>
                      {firm.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-end">
                <button
                  onClick={() => {
                    setSelectedStatus("");
                    setSelectedFirm("");
                    setSearchQuery("");
                  }}
                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800"
                >
                  Clear Filters
                </button>
              </div>
            </div>
          </Card>
        )}
      </div>

      {/* Agents Grid/List */}
      <div
        className={
          viewMode === "grid"
            ? "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
            : "space-y-4"
        }
      >
        {filteredAgents.map((agent) =>
          viewMode === "grid" ? (
            <AgentCard key={agent.id} agent={agent} />
          ) : (
            <AgentListItem key={agent.id} agent={agent} />
          ),
        )}
      </div>

      {filteredAgents.length === 0 && (
        <div className="text-center py-12">
          <Bot className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            No agents found
          </h3>
          <p className="text-gray-600">
            Try adjusting your search criteria or filters.
          </p>
        </div>
      )}
    </div>
  );
}
