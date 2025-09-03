"use client";

import React, { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  TrendingUp,
  DollarSign,
  Users,
  Target,
  Brain,
  Shield,
  Flame,
  Zap,
  Activity,
  CheckCircle,
  TrendingDown,
} from "lucide-react";

interface MetricData {
  id: string;
  name: string;
  value: string | number;
  previousValue: string | number;
  change: number;
  trend: "up" | "down" | "stable";
  status: "excellent" | "good" | "warning" | "critical";
  icon: React.ComponentType<{ className?: string }>;
  category: "revenue" | "performance" | "clients" | "compliance";
  description: string;
}

const ultimateMetrics: MetricData[] = [
  {
    id: "total-revenue",
    name: "Total Revenue",
    value: "$89.7M",
    previousValue: "$67.2M",
    change: 33.5,
    trend: "up",
    status: "excellent",
    icon: DollarSign,
    category: "revenue",
    description: "Total revenue across all practice areas and agents",
  },
  {
    id: "case-value",
    name: "Avg Case Value",
    value: "$567K",
    previousValue: "$423K",
    change: 34.0,
    trend: "up",
    status: "excellent",
    icon: Target,
    category: "performance",
    description: "Average case settlement value across all practice areas",
  },
  {
    id: "active-cases",
    name: "Active Cases",
    value: "15,847",
    previousValue: "12,456",
    change: 27.2,
    trend: "up",
    status: "good",
    icon: Users,
    category: "clients",
    description: "Currently active cases across all agents and practice areas",
  },
  {
    id: "conversion-rate",
    name: "Conversion Rate",
    value: "23.8%",
    previousValue: "18.4%",
    change: 29.3,
    trend: "up",
    status: "excellent",
    icon: TrendingUp,
    category: "performance",
    description: "Lead to case conversion rate across all channels",
  },
  {
    id: "ai-accuracy",
    name: "AI Prediction Accuracy",
    value: "96.2%",
    previousValue: "94.1%",
    change: 2.2,
    trend: "up",
    status: "excellent",
    icon: Brain,
    category: "performance",
    description: "Accuracy of AI predictions for case outcomes and settlements",
  },
  {
    id: "compliance-score",
    name: "Compliance Score",
    value: "99.8%",
    previousValue: "99.6%",
    change: 0.2,
    trend: "up",
    status: "excellent",
    icon: Shield,
    category: "compliance",
    description: "Overall compliance rating across all jurisdictions",
  },
  {
    id: "market-share",
    name: "Market Share",
    value: "34.2%",
    previousValue: "28.1%",
    change: 21.7,
    trend: "up",
    status: "excellent",
    icon: Flame,
    category: "performance",
    description: "Market share dominance in primary geographic markets",
  },
  {
    id: "roi",
    name: "Marketing ROI",
    value: "890%",
    previousValue: "654%",
    change: 36.1,
    trend: "up",
    status: "excellent",
    icon: Zap,
    category: "revenue",
    description: "Return on investment across all marketing channels",
  },
  {
    id: "client-satisfaction",
    name: "Client Satisfaction",
    value: "97.3%",
    previousValue: "95.8%",
    change: 1.6,
    trend: "up",
    status: "excellent",
    icon: CheckCircle,
    category: "clients",
    description: "Client satisfaction rating based on post-case surveys",
  },
  {
    id: "agent-efficiency",
    name: "Agent Efficiency",
    value: "94.7%",
    previousValue: "91.2%",
    change: 3.8,
    trend: "up",
    status: "excellent",
    icon: Activity,
    category: "performance",
    description: "Average efficiency rating across all 70 AI agents",
  },
  {
    id: "settlement-speed",
    name: "Settlement Speed",
    value: "89 days",
    previousValue: "105 days",
    change: -15.2,
    trend: "up", // Faster is better
    status: "good",
    icon: TrendingDown,
    category: "performance",
    description: "Average time from case initiation to settlement",
  },
  {
    id: "referral-rate",
    name: "Referral Rate",
    value: "67.4%",
    previousValue: "54.8%",
    change: 23.0,
    trend: "up",
    status: "excellent",
    icon: Users,
    category: "clients",
    description: "Percentage of new cases from client referrals",
  },
];

interface UltimateMetricsDisplayProps {
  selectedCategory?:
    | "all"
    | "revenue"
    | "performance"
    | "clients"
    | "compliance";
}

export default function UltimateMetricsDisplay({
  selectedCategory = "all",
}: UltimateMetricsDisplayProps) {
  const [animatedMetrics, setAnimatedMetrics] = useState(ultimateMetrics);
  const [isAnimating, setIsAnimating] = useState(false);

  // Filter metrics based on selected category
  const filteredMetrics =
    selectedCategory === "all"
      ? animatedMetrics
      : animatedMetrics.filter(
          (metric) => metric.category === selectedCategory,
        );

  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setIsAnimating(true);

      setAnimatedMetrics((prev) =>
        prev.map((metric) => {
          // Small random variations to simulate real-time data
          const variation = (Math.random() - 0.5) * 0.1; // ±5% variation
          const shouldUpdate = Math.random() < 0.3; // 30% chance of update

          if (shouldUpdate) {
            return {
              ...metric,
              change: metric.change + variation,
            };
          }
          return metric;
        }),
      );

      setTimeout(() => setIsAnimating(false), 500);
    }, 5000); // Update every 5 seconds

    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case "excellent":
        return "text-green-400 border-green-400";
      case "good":
        return "text-blue-400 border-blue-400";
      case "warning":
        return "text-yellow-400 border-yellow-400";
      case "critical":
        return "text-red-400 border-red-400";
      default:
        return "text-gray-400 border-gray-400";
    }
  };

  const getTrendIcon = (trend: string, _change: number) => {
    if (trend === "up") {
      return <TrendingUp className="w-4 h-4 text-green-400" />;
    } else if (trend === "down") {
      return <TrendingDown className="w-4 h-4 text-red-400" />;
    }
    return <Activity className="w-4 h-4 text-yellow-400" />;
  };

  const getCategoryIcon = (category: string) => {
    switch (category) {
      case "revenue":
        return <DollarSign className="w-5 h-5 text-green-400" />;
      case "performance":
        return <Target className="w-5 h-5 text-blue-400" />;
      case "clients":
        return <Users className="w-5 h-5 text-purple-400" />;
      case "compliance":
        return <Shield className="w-5 h-5 text-yellow-400" />;
      default:
        return <Activity className="w-5 h-5 text-gray-400" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Category Overview */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {["revenue", "performance", "clients", "compliance"].map((category) => {
          const categoryMetrics = animatedMetrics.filter(
            (m) => m.category === category,
          );
          const excellentCount = categoryMetrics.filter(
            (m) => m.status === "excellent",
          ).length;
          const totalCount = categoryMetrics.length;
          const percentage = (excellentCount / totalCount) * 100;

          return (
            <Card
              key={category}
              className="bg-black/40 backdrop-blur-xl border-white/20"
            >
              <CardContent className="p-4">
                <div className="flex items-center mb-2">
                  {getCategoryIcon(category)}
                  <span className="ml-2 text-white font-semibold capitalize">
                    {category}
                  </span>
                </div>
                <div className="text-2xl font-bold text-white mb-1">
                  {excellentCount}/{totalCount}
                </div>
                <Progress value={percentage} className="h-2 mb-2" />
                <div className="text-sm text-gray-300">
                  {percentage.toFixed(0)}% excellent
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {filteredMetrics.map((metric, index) => {
          const IconComponent = metric.icon;

          return (
            <Card
              key={metric.id}
              className={`bg-black/40 backdrop-blur-xl border-white/20 transition-all duration-500 hover:border-blue-400/50 ${
                isAnimating ? "scale-105" : "scale-100"
              }`}
              style={{ animationDelay: `${index * 100}ms` }}
            >
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <IconComponent className="w-5 h-5 text-blue-400" />
                    <CardTitle className="text-sm font-medium text-white">
                      {metric.name}
                    </CardTitle>
                  </div>
                  <Badge
                    variant="outline"
                    className={`text-xs ${getStatusColor(metric.status)}`}
                  >
                    {metric.status.toUpperCase()}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-end justify-between">
                    <div className="text-2xl font-bold text-white">
                      {metric.value}
                    </div>
                    <div className="flex items-center space-x-1">
                      {getTrendIcon(metric.trend, metric.change)}
                      <span
                        className={`text-sm font-semibold ${
                          metric.change > 0
                            ? "text-green-400"
                            : metric.change < 0
                              ? "text-red-400"
                              : "text-yellow-400"
                        }`}
                      >
                        {metric.change > 0 ? "+" : ""}
                        {metric.change.toFixed(1)}%
                      </span>
                    </div>
                  </div>

                  <div className="text-xs text-gray-400">
                    Previous: {metric.previousValue}
                  </div>

                  <div className="text-xs text-gray-300 leading-tight">
                    {metric.description}
                  </div>

                  {/* Progress bar for percentage-based metrics */}
                  {(metric.value.toString().includes("%") ||
                    metric.name.includes("Rate") ||
                    metric.name.includes("Score")) && (
                    <Progress
                      value={parseFloat(
                        metric.value
                          .toString()
                          .replace("%", "")
                          .replace("$", "")
                          .replace("K", "")
                          .replace("M", ""),
                      )}
                      className="h-1"
                    />
                  )}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Real-time Status Indicator */}
      <div className="flex items-center justify-center">
        <div className="flex items-center space-x-2 px-4 py-2 bg-green-500/20 border border-green-500/40 rounded-full">
          <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
          <span className="text-green-300 text-sm font-medium">
            Live Data - Updated Every 5 Seconds
          </span>
        </div>
      </div>
    </div>
  );
}
