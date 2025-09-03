"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  BarChart3,
  LineChart,
  TrendingUp,
  TrendingDown,
  DollarSign,
  Target,
  Users,
  Brain,
  Award,
  Zap,
  AlertTriangle,
  CheckCircle,
  Activity,
  Shield,
  Clock,
  ThumbsUp,
  Star,
} from "lucide-react";

interface PerformanceMetric {
  id: string;
  name: string;
  category: "financial" | "marketing" | "operational" | "competitive";
  currentValue: number;
  previousValue: number;
  target: number;
  unit: string;
  trend: "up" | "down" | "stable";
  changePercent: number;
  benchmark: number;
  status: "excellent" | "good" | "warning" | "critical";
  forecast: {
    nextMonth: number;
    nextQuarter: number;
    nextYear: number;
  };
}

interface CompetitiveIntelligence {
  competitor: string;
  marketShare: number;
  onlinePresence: number;
  avgCaseValue: number;
  clientSatisfaction: number;
  digitalMaturity: number;
  weaknesses: string[];
  opportunities: string[];
  threat_level: "low" | "medium" | "high";
}

interface PredictiveInsight {
  id: string;
  type: "opportunity" | "risk" | "trend" | "recommendation";
  title: string;
  description: string;
  confidence: number;
  impact: "low" | "medium" | "high";
  timeframe: string;
  actionItems: string[];
  estimatedValue: number;
  priority: number;
}

interface ExecutiveReport {
  period: string;
  keyHighlights: string[];
  concerns: string[];
  recommendations: string[];
  financialSummary: {
    revenue: number;
    growth: number;
    profitMargin: number;
    clientAcquisitionCost: number;
    lifetimeValue: number;
  };
  operationalSummary: {
    caseVolume: number;
    conversionRate: number;
    clientSatisfaction: number;
    teamProductivity: number;
  };
  marketingSummary: {
    totalSpend: number;
    roi: number;
    leadGeneration: number;
    brandAwareness: number;
  };
}

export default function PerformanceAnalytics() {
  const [selectedTimeframe, setSelectedTimeframe] = useState<
    "month" | "quarter" | "year"
  >("quarter");
  const [viewType, setViewType] = useState<
    "overview" | "predictive" | "competitive" | "executive"
  >("overview");

  const performanceMetrics: PerformanceMetric[] = [
    {
      id: "revenue",
      name: "Total Revenue",
      category: "financial",
      currentValue: 2847000,
      previousValue: 2156000,
      target: 3200000,
      unit: "$",
      trend: "up",
      changePercent: 32.1,
      benchmark: 2400000,
      status: "excellent",
      forecast: {
        nextMonth: 3100000,
        nextQuarter: 3850000,
        nextYear: 4200000,
      },
    },
    {
      id: "client_acquisition_cost",
      name: "Client Acquisition Cost",
      category: "marketing",
      currentValue: 892,
      previousValue: 1150,
      target: 750,
      unit: "$",
      trend: "down",
      changePercent: -22.4,
      benchmark: 980,
      status: "good",
      forecast: {
        nextMonth: 820,
        nextQuarter: 780,
        nextYear: 720,
      },
    },
    {
      id: "client_lifetime_value",
      name: "Client Lifetime Value",
      category: "financial",
      currentValue: 24500,
      previousValue: 22800,
      target: 28000,
      unit: "$",
      trend: "up",
      changePercent: 7.5,
      benchmark: 21500,
      status: "good",
      forecast: {
        nextMonth: 25200,
        nextQuarter: 26800,
        nextYear: 29500,
      },
    },
    {
      id: "conversion_rate",
      name: "Lead to Client Conversion",
      category: "operational",
      currentValue: 23.7,
      previousValue: 19.2,
      target: 25.0,
      unit: "%",
      trend: "up",
      changePercent: 23.4,
      benchmark: 18.5,
      status: "excellent",
      forecast: {
        nextMonth: 24.2,
        nextQuarter: 25.8,
        nextYear: 27.5,
      },
    },
    {
      id: "market_share",
      name: "Local Market Share",
      category: "competitive",
      currentValue: 23.7,
      previousValue: 18.9,
      target: 30.0,
      unit: "%",
      trend: "up",
      changePercent: 25.4,
      benchmark: 15.2,
      status: "excellent",
      forecast: {
        nextMonth: 24.5,
        nextQuarter: 27.2,
        nextYear: 32.1,
      },
    },
    {
      id: "client_satisfaction",
      name: "Client Satisfaction Score",
      category: "operational",
      currentValue: 4.8,
      previousValue: 4.5,
      target: 4.9,
      unit: "/5.0",
      trend: "up",
      changePercent: 6.7,
      benchmark: 4.2,
      status: "excellent",
      forecast: {
        nextMonth: 4.82,
        nextQuarter: 4.87,
        nextYear: 4.92,
      },
    },
    {
      id: "brand_awareness",
      name: "Brand Awareness",
      category: "marketing",
      currentValue: 67.3,
      previousValue: 52.1,
      target: 75.0,
      unit: "%",
      trend: "up",
      changePercent: 29.2,
      benchmark: 45.8,
      status: "good",
      forecast: {
        nextMonth: 69.5,
        nextQuarter: 73.2,
        nextYear: 78.9,
      },
    },
    {
      id: "case_resolution_time",
      name: "Average Case Resolution",
      category: "operational",
      currentValue: 8.4,
      previousValue: 11.2,
      target: 7.5,
      unit: "months",
      trend: "down",
      changePercent: -25.0,
      benchmark: 10.8,
      status: "good",
      forecast: {
        nextMonth: 8.1,
        nextQuarter: 7.8,
        nextYear: 7.2,
      },
    },
  ];

  const competitiveIntelligence: CompetitiveIntelligence[] = [
    {
      competitor: "Regional Law Group",
      marketShare: 18.5,
      onlinePresence: 72,
      avgCaseValue: 18500,
      clientSatisfaction: 4.1,
      digitalMaturity: 68,
      weaknesses: [
        "Limited digital marketing",
        "Older partner demographics",
        "No AI tools",
      ],
      opportunities: [
        "Expand practice areas",
        "Improve online reviews",
        "Modern website",
      ],
      threat_level: "medium",
    },
    {
      competitor: "Metro Legal Services",
      marketShare: 15.2,
      onlinePresence: 85,
      avgCaseValue: 22000,
      clientSatisfaction: 4.4,
      digitalMaturity: 82,
      weaknesses: [
        "High fees",
        "Limited community presence",
        "Poor phone response",
      ],
      opportunities: [
        "Social media growth",
        "Community events",
        "Referral programs",
      ],
      threat_level: "high",
    },
    {
      competitor: "City Attorney Network",
      marketShare: 12.8,
      onlinePresence: 61,
      avgCaseValue: 15800,
      clientSatisfaction: 3.9,
      digitalMaturity: 54,
      weaknesses: [
        "Outdated technology",
        "Poor client communication",
        "Limited specialization",
      ],
      opportunities: [
        "Technology upgrade",
        "Staff training",
        "Niche specialization",
      ],
      threat_level: "low",
    },
  ];

  const predictiveInsights: PredictiveInsight[] = [
    {
      id: "1",
      type: "opportunity",
      title: "Medical Malpractice Market Entry",
      description:
        "AI analysis suggests strong opportunity in medical malpractice based on case complexity expertise and market gaps.",
      confidence: 87,
      impact: "high",
      timeframe: "6-12 months",
      actionItems: [
        "Hire specialized medical malpractice attorney",
        "Partner with medical experts",
        "Develop medical review process",
        "Create specialized marketing campaigns",
      ],
      estimatedValue: 850000,
      priority: 1,
    },
    {
      id: "2",
      type: "risk",
      title: "Competitor Digital Advancement",
      description:
        "Metro Legal Services is rapidly improving their digital presence and may capture market share.",
      confidence: 73,
      impact: "medium",
      timeframe: "3-6 months",
      actionItems: [
        "Accelerate digital transformation",
        "Increase social media presence",
        "Improve online review management",
        "Launch competitive advertising",
      ],
      estimatedValue: -320000,
      priority: 2,
    },
    {
      id: "3",
      type: "trend",
      title: "Growing Demand for Elder Law Services",
      description:
        "Demographic trends indicate 40% increase in elder law needs over next 5 years.",
      confidence: 92,
      impact: "high",
      timeframe: "12-24 months",
      actionItems: [
        "Develop elder law practice group",
        "Partner with senior communities",
        "Create educational content",
        "Train staff on elder law issues",
      ],
      estimatedValue: 650000,
      priority: 3,
    },
    {
      id: "4",
      type: "recommendation",
      title: "Implement AI-Powered Case Assessment",
      description:
        "Machine learning can improve case value predictions by 35% and reduce assessment time by 60%.",
      confidence: 81,
      impact: "medium",
      timeframe: "2-4 months",
      actionItems: [
        "Select AI platform",
        "Train staff on new tools",
        "Integrate with case management",
        "Monitor performance metrics",
      ],
      estimatedValue: 180000,
      priority: 4,
    },
  ];

  const executiveReport: ExecutiveReport = {
    period: "Q4 2024",
    keyHighlights: [
      "Revenue increased 32.1% YoY, exceeding targets by 15%",
      "Client acquisition cost reduced by 22.4% through optimized marketing",
      "Market share grew to 23.7%, establishing regional leadership",
      "Client satisfaction reached 4.8/5.0, highest in firm history",
      "Successfully launched podcast advertising with 340% ROI",
    ],
    concerns: [
      "Increasing competition from Metro Legal Services digital expansion",
      "Case resolution time still above target despite improvements",
      "Need for specialized expertise in emerging practice areas",
      "Capacity constraints limiting growth potential",
    ],
    recommendations: [
      "Invest in medical malpractice practice development",
      "Accelerate digital transformation initiatives",
      "Expand team capacity through strategic hiring",
      "Implement AI-powered case assessment tools",
      "Develop elder law practice group to capture demographic trends",
    ],
    financialSummary: {
      revenue: 2847000,
      growth: 32.1,
      profitMargin: 42.3,
      clientAcquisitionCost: 892,
      lifetimeValue: 24500,
    },
    operationalSummary: {
      caseVolume: 1247,
      conversionRate: 23.7,
      clientSatisfaction: 4.8,
      teamProductivity: 87.2,
    },
    marketingSummary: {
      totalSpend: 125000,
      roi: 284,
      leadGeneration: 2847,
      brandAwareness: 67.3,
    },
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "excellent":
        return "bg-green-100 text-green-800";
      case "good":
        return "bg-blue-100 text-blue-800";
      case "warning":
        return "bg-yellow-100 text-yellow-800";
      case "critical":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case "up":
        return <TrendingUp className="w-4 h-4 text-green-600" />;
      case "down":
        return <TrendingDown className="w-4 h-4 text-red-600" />;
      default:
        return <Activity className="w-4 h-4 text-gray-600" />;
    }
  };

  const getImpactColor = (impact: string) => {
    switch (impact) {
      case "high":
        return "bg-red-100 text-red-800";
      case "medium":
        return "bg-yellow-100 text-yellow-800";
      case "low":
        return "bg-green-100 text-green-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getInsightIcon = (type: string) => {
    switch (type) {
      case "opportunity":
        return <Target className="w-5 h-5 text-green-600" />;
      case "risk":
        return <AlertTriangle className="w-5 h-5 text-red-600" />;
      case "trend":
        return <TrendingUp className="w-5 h-5 text-blue-600" />;
      case "recommendation":
        return <Zap className="w-5 h-5 text-purple-600" />;
      default:
        return <Brain className="w-5 h-5 text-gray-600" />;
    }
  };

  const getThreatColor = (level: string) => {
    switch (level) {
      case "high":
        return "bg-red-100 text-red-800";
      case "medium":
        return "bg-yellow-100 text-yellow-800";
      case "low":
        return "bg-green-100 text-green-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  return (
    <div className="space-y-6">
      {/* View Mode Selector */}
      <div className="flex gap-2 mb-6">
        {[
          { key: "overview", label: "Performance Overview", icon: BarChart3 },
          { key: "predictive", label: "Predictive Analytics", icon: Brain },
          {
            key: "competitive",
            label: "Competitive Intelligence",
            icon: Shield,
          },
          { key: "executive", label: "Executive Report", icon: Award },
        ].map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setViewType(key as any)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg border transition ${
              viewType === key
                ? "bg-blue-600 text-white border-blue-600"
                : "bg-white text-gray-700 border-gray-300 hover:border-gray-400"
            }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </div>

      {/* Performance Overview */}
      {viewType === "overview" && (
        <div className="space-y-6">
          {/* Key Performance Indicators */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {performanceMetrics.slice(0, 4).map((metric) => (
              <Card key={metric.id}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">
                    {metric.name}
                  </CardTitle>
                  <div className="flex items-center gap-1">
                    {getTrendIcon(metric.trend)}
                    <Badge
                      className={getStatusColor(metric.status)}
                      variant="secondary"
                    >
                      {metric.status}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {metric.unit === "$"
                      ? `$${(metric.currentValue / 1000).toFixed(0)}K`
                      : metric.unit === "%"
                        ? `${metric.currentValue}%`
                        : metric.unit === "/5.0"
                          ? metric.currentValue.toFixed(1)
                          : `${metric.currentValue}${metric.unit}`}
                  </div>
                  <div className="flex items-center mt-2">
                    <span
                      className={`text-sm font-medium ${
                        metric.changePercent > 0
                          ? "text-green-600"
                          : "text-red-600"
                      }`}
                    >
                      {metric.changePercent > 0 ? "+" : ""}
                      {metric.changePercent.toFixed(1)}%
                    </span>
                    <span className="text-sm text-muted-foreground ml-2">
                      vs previous
                    </span>
                  </div>
                  <Progress
                    value={(metric.currentValue / metric.target) * 100}
                    className="mt-2"
                  />
                  <div className="text-xs text-muted-foreground mt-1">
                    Target:{" "}
                    {metric.unit === "$"
                      ? `$${(metric.target / 1000).toFixed(0)}K`
                      : `${metric.target}${metric.unit}`}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Detailed Metrics */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <LineChart className="w-5 h-5 text-blue-600" />
                Comprehensive Performance Metrics
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-2">Metric</th>
                      <th className="text-left py-2">Current</th>
                      <th className="text-left py-2">Previous</th>
                      <th className="text-left py-2">Change</th>
                      <th className="text-left py-2">Target</th>
                      <th className="text-left py-2">Benchmark</th>
                      <th className="text-left py-2">Forecast</th>
                      <th className="text-left py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {performanceMetrics.map((metric) => (
                      <tr key={metric.id} className="border-b hover:bg-gray-50">
                        <td className="py-3">
                          <div className="font-medium">{metric.name}</div>
                          <div className="text-xs text-gray-500 capitalize">
                            {metric.category}
                          </div>
                        </td>
                        <td className="py-3 font-semibold">
                          {metric.unit === "$"
                            ? `$${(metric.currentValue / 1000).toFixed(0)}K`
                            : metric.unit === "%"
                              ? `${metric.currentValue}%`
                              : metric.unit === "/5.0"
                                ? metric.currentValue.toFixed(1)
                                : `${metric.currentValue}${metric.unit}`}
                        </td>
                        <td className="py-3 text-gray-600">
                          {metric.unit === "$"
                            ? `$${(metric.previousValue / 1000).toFixed(0)}K`
                            : metric.unit === "%"
                              ? `${metric.previousValue}%`
                              : metric.unit === "/5.0"
                                ? metric.previousValue.toFixed(1)
                                : `${metric.previousValue}${metric.unit}`}
                        </td>
                        <td className="py-3">
                          <div className="flex items-center gap-1">
                            {getTrendIcon(metric.trend)}
                            <span
                              className={`font-medium ${
                                metric.changePercent > 0
                                  ? "text-green-600"
                                  : "text-red-600"
                              }`}
                            >
                              {metric.changePercent > 0 ? "+" : ""}
                              {metric.changePercent.toFixed(1)}%
                            </span>
                          </div>
                        </td>
                        <td className="py-3 text-gray-600">
                          {metric.unit === "$"
                            ? `$${(metric.target / 1000).toFixed(0)}K`
                            : `${metric.target}${metric.unit}`}
                        </td>
                        <td className="py-3 text-gray-600">
                          {metric.unit === "$"
                            ? `$${(metric.benchmark / 1000).toFixed(0)}K`
                            : `${metric.benchmark}${metric.unit}`}
                        </td>
                        <td className="py-3 text-purple-600 font-medium">
                          {metric.unit === "$"
                            ? `$${(metric.forecast.nextQuarter / 1000).toFixed(0)}K`
                            : `${metric.forecast.nextQuarter}${metric.unit}`}
                        </td>
                        <td className="py-3">
                          <Badge
                            className={getStatusColor(metric.status)}
                            variant="secondary"
                          >
                            {metric.status}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Predictive Analytics */}
      {viewType === "predictive" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="w-5 h-5 text-purple-600" />
                AI-Powered Predictive Insights
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {predictiveInsights
                  .sort((a, b) => a.priority - b.priority)
                  .map((insight) => (
                    <div key={insight.id} className="p-4 border rounded-lg">
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex items-center gap-3">
                          <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                            {getInsightIcon(insight.type)}
                          </div>
                          <div>
                            <h4 className="font-semibold">{insight.title}</h4>
                            <p className="text-sm text-gray-600">
                              {insight.description}
                            </p>
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="flex items-center gap-2 mb-1">
                            <Badge
                              className={getImpactColor(insight.impact)}
                              variant="secondary"
                            >
                              {insight.impact} impact
                            </Badge>
                            <Badge variant="outline">
                              {insight.confidence}% confidence
                            </Badge>
                          </div>
                          <div className="text-lg font-bold text-green-600">
                            {insight.estimatedValue > 0 ? "+" : ""}$
                            {(insight.estimatedValue / 1000).toFixed(0)}K
                          </div>
                          <div className="text-xs text-gray-500">
                            {insight.timeframe}
                          </div>
                        </div>
                      </div>

                      <div className="space-y-2">
                        <div className="text-sm font-medium">Action Items:</div>
                        <ul className="text-sm text-gray-600 space-y-1">
                          {insight.actionItems.map((item, index) => (
                            <li key={index} className="flex items-center gap-2">
                              <CheckCircle className="w-3 h-3 text-blue-600 flex-shrink-0" />
                              {item}
                            </li>
                          ))}
                        </ul>
                      </div>

                      <div className="flex items-center justify-between mt-4 pt-3 border-t">
                        <span className="text-sm text-gray-500">
                          Priority #{insight.priority}
                        </span>
                        <button className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition text-sm">
                          Create Action Plan
                        </button>
                      </div>
                    </div>
                  ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Competitive Intelligence */}
      {viewType === "competitive" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-orange-600" />
                Competitive Intelligence Dashboard
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                {competitiveIntelligence.map((competitor, index) => (
                  <div key={index} className="p-4 border rounded-lg">
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <h4 className="font-semibold text-lg">
                          {competitor.competitor}
                        </h4>
                        <div className="flex items-center gap-4 mt-2 text-sm text-gray-600">
                          <span>Market Share: {competitor.marketShare}%</span>
                          <span>
                            Avg Case Value: $
                            {competitor.avgCaseValue.toLocaleString()}
                          </span>
                          <Badge
                            className={getThreatColor(competitor.threat_level)}
                            variant="secondary"
                          >
                            {competitor.threat_level} threat
                          </Badge>
                        </div>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-4">
                      <div>
                        <div className="text-sm text-gray-600 mb-1">
                          Market Share
                        </div>
                        <div className="font-semibold">
                          {competitor.marketShare}%
                        </div>
                        <Progress
                          value={competitor.marketShare}
                          className="mt-1 h-2"
                        />
                      </div>
                      <div>
                        <div className="text-sm text-gray-600 mb-1">
                          Online Presence
                        </div>
                        <div className="font-semibold">
                          {competitor.onlinePresence}/100
                        </div>
                        <Progress
                          value={competitor.onlinePresence}
                          className="mt-1 h-2"
                        />
                      </div>
                      <div>
                        <div className="text-sm text-gray-600 mb-1">
                          Client Satisfaction
                        </div>
                        <div className="font-semibold flex items-center gap-1">
                          <Star className="w-3 h-3 text-yellow-500 fill-current" />
                          {competitor.clientSatisfaction}
                        </div>
                        <Progress
                          value={competitor.clientSatisfaction * 20}
                          className="mt-1 h-2"
                        />
                      </div>
                      <div>
                        <div className="text-sm text-gray-600 mb-1">
                          Digital Maturity
                        </div>
                        <div className="font-semibold">
                          {competitor.digitalMaturity}/100
                        </div>
                        <Progress
                          value={competitor.digitalMaturity}
                          className="mt-1 h-2"
                        />
                      </div>
                      <div>
                        <div className="text-sm text-gray-600 mb-1">
                          Case Value
                        </div>
                        <div className="font-semibold">
                          ${(competitor.avgCaseValue / 1000).toFixed(0)}K
                        </div>
                        <Progress
                          value={(competitor.avgCaseValue / 30000) * 100}
                          className="mt-1 h-2"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <div className="text-sm font-medium text-red-600 mb-2">
                          Identified Weaknesses
                        </div>
                        <ul className="text-sm text-gray-600 space-y-1">
                          {competitor.weaknesses.map((weakness, i) => (
                            <li key={i} className="flex items-center gap-2">
                              <AlertTriangle className="w-3 h-3 text-red-500 flex-shrink-0" />
                              {weakness}
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <div className="text-sm font-medium text-blue-600 mb-2">
                          Market Opportunities
                        </div>
                        <ul className="text-sm text-gray-600 space-y-1">
                          {competitor.opportunities.map((opportunity, i) => (
                            <li key={i} className="flex items-center gap-2">
                              <Target className="w-3 h-3 text-blue-500 flex-shrink-0" />
                              {opportunity}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Executive Report */}
      {viewType === "executive" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Award className="w-5 h-5 text-gold-600" />
                Executive Summary Report - {executiveReport.period}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {/* Financial Summary */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6 mb-6">
                <div className="text-center p-4 bg-green-50 rounded-lg">
                  <DollarSign className="w-8 h-8 text-green-600 mx-auto mb-2" />
                  <div className="text-2xl font-bold text-green-900">
                    $
                    {(
                      executiveReport.financialSummary.revenue / 1000000
                    ).toFixed(1)}
                    M
                  </div>
                  <div className="text-sm text-green-700">Total Revenue</div>
                  <div className="text-xs text-green-600">
                    +{executiveReport.financialSummary.growth}% YoY
                  </div>
                </div>

                <div className="text-center p-4 bg-blue-50 rounded-lg">
                  <Target className="w-8 h-8 text-blue-600 mx-auto mb-2" />
                  <div className="text-2xl font-bold text-blue-900">
                    {executiveReport.financialSummary.profitMargin}%
                  </div>
                  <div className="text-sm text-blue-700">Profit Margin</div>
                  <div className="text-xs text-blue-600">Industry leading</div>
                </div>

                <div className="text-center p-4 bg-purple-50 rounded-lg">
                  <Users className="w-8 h-8 text-purple-600 mx-auto mb-2" />
                  <div className="text-2xl font-bold text-purple-900">
                    $
                    {(
                      executiveReport.financialSummary.lifetimeValue / 1000
                    ).toFixed(0)}
                    K
                  </div>
                  <div className="text-sm text-purple-700">Client LTV</div>
                  <div className="text-xs text-purple-600">
                    {(
                      executiveReport.financialSummary.lifetimeValue /
                      executiveReport.financialSummary.clientAcquisitionCost
                    ).toFixed(1)}
                    x CAC
                  </div>
                </div>

                <div className="text-center p-4 bg-orange-50 rounded-lg">
                  <Activity className="w-8 h-8 text-orange-600 mx-auto mb-2" />
                  <div className="text-2xl font-bold text-orange-900">
                    {executiveReport.operationalSummary.conversionRate}%
                  </div>
                  <div className="text-sm text-orange-700">Conversion Rate</div>
                  <div className="text-xs text-orange-600">
                    Above industry avg
                  </div>
                </div>

                <div className="text-center p-4 bg-pink-50 rounded-lg">
                  <ThumbsUp className="w-8 h-8 text-pink-600 mx-auto mb-2" />
                  <div className="text-2xl font-bold text-pink-900">
                    {executiveReport.operationalSummary.clientSatisfaction}
                  </div>
                  <div className="text-sm text-pink-700">
                    Client Satisfaction
                  </div>
                  <div className="text-xs text-pink-600">
                    Highest in firm history
                  </div>
                </div>
              </div>

              {/* Key Highlights */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                <div>
                  <h4 className="font-semibold text-green-800 mb-3 flex items-center gap-2">
                    <CheckCircle className="w-4 h-4" />
                    Key Highlights
                  </h4>
                  <ul className="space-y-2">
                    {executiveReport.keyHighlights.map((highlight, index) => (
                      <li
                        key={index}
                        className="text-sm text-gray-700 flex items-start gap-2"
                      >
                        <div className="w-1.5 h-1.5 bg-green-500 rounded-full mt-2 flex-shrink-0"></div>
                        {highlight}
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h4 className="font-semibold text-yellow-800 mb-3 flex items-center gap-2">
                    <Clock className="w-4 h-4" />
                    Areas of Concern
                  </h4>
                  <ul className="space-y-2">
                    {executiveReport.concerns.map((concern, index) => (
                      <li
                        key={index}
                        className="text-sm text-gray-700 flex items-start gap-2"
                      >
                        <div className="w-1.5 h-1.5 bg-yellow-500 rounded-full mt-2 flex-shrink-0"></div>
                        {concern}
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h4 className="font-semibold text-blue-800 mb-3 flex items-center gap-2">
                    <Zap className="w-4 h-4" />
                    Strategic Recommendations
                  </h4>
                  <ul className="space-y-2">
                    {executiveReport.recommendations.map(
                      (recommendation, index) => (
                        <li
                          key={index}
                          className="text-sm text-gray-700 flex items-start gap-2"
                        >
                          <div className="w-1.5 h-1.5 bg-blue-500 rounded-full mt-2 flex-shrink-0"></div>
                          {recommendation}
                        </li>
                      ),
                    )}
                  </ul>
                </div>
              </div>

              {/* Marketing Performance */}
              <div className="p-4 bg-gray-50 rounded-lg">
                <h4 className="font-semibold mb-3">
                  Marketing Performance Summary
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <div className="text-gray-600">Total Marketing Spend</div>
                    <div className="text-xl font-bold">
                      $
                      {(
                        executiveReport.marketingSummary.totalSpend / 1000
                      ).toFixed(0)}
                      K
                    </div>
                  </div>
                  <div>
                    <div className="text-gray-600">Marketing ROI</div>
                    <div className="text-xl font-bold text-green-600">
                      {executiveReport.marketingSummary.roi}%
                    </div>
                  </div>
                  <div>
                    <div className="text-gray-600">Leads Generated</div>
                    <div className="text-xl font-bold">
                      {executiveReport.marketingSummary.leadGeneration.toLocaleString()}
                    </div>
                  </div>
                  <div>
                    <div className="text-gray-600">Brand Awareness</div>
                    <div className="text-xl font-bold">
                      {executiveReport.marketingSummary.brandAwareness}%
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
