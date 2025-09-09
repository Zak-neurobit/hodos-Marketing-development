"use client";

import { useState } from "react";
import Link from "next/link";
import {
  Users,
  DollarSign,
  Target,
  Zap,
  Plus,
  ArrowUp,
  ArrowDown,
  Eye,
  ChevronRight,
  Play,
  Pause,
  Edit2,
  Copy,
  BarChart3,
  Sparkles,
  Award,
  Bell,
  HelpCircle,
  Settings,
  Rocket,
  CheckCircle,
  Clock,
  AlertCircle,
} from "lucide-react";
import { GoldenButton } from "@/components/ui/golden-button";
import { LuxuryCard } from "@/components/ui/luxury-card";

interface QuickAction {
  id: string;
  title: string;
  description: string;
  icon: React.ElementType;
  color: string;
  href: string;
}

interface Campaign {
  id: string;
  name: string;
  status: "active" | "paused" | "completed";
  type: string;
  budget: number;
  spent: number;
  clicks: number;
  conversions: number;
  impressions: number;
  performance: number;
}

const quickActions: QuickAction[] = [
  {
    id: "new-campaign",
    title: "Launch Campaign",
    description: "Create a new marketing campaign",
    icon: Rocket,
    color: "from-blue-500 to-purple-500",
    href: "/campaigns/new",
  },
  {
    id: "ai-insights",
    title: "AI Insights",
    description: "Get AI-powered recommendations",
    icon: Sparkles,
    color: "from-purple-500 to-pink-500",
    href: "/insights",
  },
  {
    id: "reports",
    title: "View Reports",
    description: "Check your performance reports",
    icon: BarChart3,
    color: "from-green-500 to-emerald-500",
    href: "/reports",
  },
  {
    id: "audience",
    title: "Manage Audience",
    description: "Build and manage your audiences",
    icon: Users,
    color: "from-orange-500 to-red-500",
    href: "/audience",
  },
];

const mockCampaigns: Campaign[] = [
  {
    id: "1",
    name: "Summer Sale 2025",
    status: "active",
    type: "Conversion",
    budget: 5000,
    spent: 3200,
    clicks: 1250,
    conversions: 45,
    impressions: 25000,
    performance: 85,
  },
  {
    id: "2",
    name: "Brand Awareness Push",
    status: "active",
    type: "Awareness",
    budget: 3000,
    spent: 1800,
    clicks: 890,
    conversions: 12,
    impressions: 45000,
    performance: 72,
  },
  {
    id: "3",
    name: "Holiday Special",
    status: "paused",
    type: "Sales",
    budget: 8000,
    spent: 4500,
    clicks: 2100,
    conversions: 98,
    impressions: 35000,
    performance: 90,
  },
];

export default function MarketingDashboard() {
  const [showWelcome, setShowWelcome] = useState(true);
  const [userLevel] = useState(3); // Gamification level
  const [points] = useState(1250); // Gamification points

  // Simulated metrics with friendly names
  const metrics = {
    totalReach: "2.4M",
    newCustomers: "342",
    revenue: "$47,890",
    campaignSuccess: "89%",
  };

  // Performance trend (simplified)
  const performanceTrend = {
    reach: { value: "+12%", isUp: true },
    customers: { value: "+24%", isUp: true },
    revenue: { value: "+18%", isUp: true },
    success: { value: "+5%", isUp: true },
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0f1420] via-[#192d5c] to-[#0f1420] p-6">
      <div className="max-w-7xl mx-auto">
        {/* Welcome Banner */}
        {showWelcome && (
          <div className="mb-6 p-6 bg-gradient-to-r from-[hsl(var(--gold)/0.1)] to-[hsl(var(--champagne-gold)/0.1)] rounded-xl border border-[hsl(var(--gold)/0.3)] relative">
            <button
              onClick={() => setShowWelcome(false)}
              className="absolute top-2 right-2 text-[hsl(var(--ivory))] opacity-60 hover:opacity-100"
            >
              ×
            </button>
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-heading text-white mb-2">
                  Welcome back! Your marketing is performing great 🎯
                </h1>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  {
                    "You have 3 active campaigns bringing in new customers. Here's what's happening today."
                  }
                </p>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-center">
                  <div className="text-xs text-[hsl(var(--ivory))] opacity-60 mb-1">
                    Your Level
                  </div>
                  <div className="flex items-center gap-2">
                    <Award className="w-5 h-5 text-[hsl(var(--gold))]" />
                    <span className="text-xl font-bold text-white">
                      Level {userLevel}
                    </span>
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-xs text-[hsl(var(--ivory))] opacity-60 mb-1">
                    Points
                  </div>
                  <div className="text-xl font-bold text-[hsl(var(--gold))]">
                    {points.toLocaleString()}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Header with Quick Actions */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-heading text-white mb-2">
              Marketing Dashboard
            </h1>
            <p className="text-[hsl(var(--ivory))] opacity-80">
              Everything you need to manage your marketing
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button className="p-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-[hsl(var(--ivory))] hover:border-[hsl(var(--gold)/0.5)] transition-all">
              <Bell className="w-5 h-5" />
            </button>
            <button className="p-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-[hsl(var(--ivory))] hover:border-[hsl(var(--gold)/0.5)] transition-all">
              <HelpCircle className="w-5 h-5" />
            </button>
            <button className="p-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-[hsl(var(--ivory))] hover:border-[hsl(var(--gold)/0.5)] transition-all">
              <Settings className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Key Metrics - Visual and Simple */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <LuxuryCard variant="floating" glow="gold">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 rounded-full bg-gradient-to-br from-purple-500 to-pink-500">
                <Eye className="w-6 h-6 text-white" />
              </div>
              <div
                className={`flex items-center gap-1 ${performanceTrend.reach.isUp ? "text-green-400" : "text-red-400"}`}
              >
                {performanceTrend.reach.isUp ? (
                  <ArrowUp className="w-4 h-4" />
                ) : (
                  <ArrowDown className="w-4 h-4" />
                )}
                <span className="text-sm font-medium">
                  {performanceTrend.reach.value}
                </span>
              </div>
            </div>
            <div>
              <div className="text-3xl font-bold text-white mb-1">
                {metrics.totalReach}
              </div>
              <div className="text-sm text-[hsl(var(--ivory))] opacity-80">
                People Reached
              </div>
              <div className="text-xs text-[hsl(var(--gold))] mt-2">
                Great performance!
              </div>
            </div>
          </LuxuryCard>

          <LuxuryCard variant="floating" glow="gold">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 rounded-full bg-gradient-to-br from-blue-500 to-cyan-500">
                <Users className="w-6 h-6 text-white" />
              </div>
              <div
                className={`flex items-center gap-1 ${performanceTrend.customers.isUp ? "text-green-400" : "text-red-400"}`}
              >
                {performanceTrend.customers.isUp ? (
                  <ArrowUp className="w-4 h-4" />
                ) : (
                  <ArrowDown className="w-4 h-4" />
                )}
                <span className="text-sm font-medium">
                  {performanceTrend.customers.value}
                </span>
              </div>
            </div>
            <div>
              <div className="text-3xl font-bold text-white mb-1">
                {metrics.newCustomers}
              </div>
              <div className="text-sm text-[hsl(var(--ivory))] opacity-80">
                New Customers
              </div>
              <div className="text-xs text-[hsl(var(--gold))] mt-2">
                Keep it up!
              </div>
            </div>
          </LuxuryCard>

          <LuxuryCard variant="floating" glow="gold">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 rounded-full bg-gradient-to-br from-green-500 to-emerald-500">
                <DollarSign className="w-6 h-6 text-white" />
              </div>
              <div
                className={`flex items-center gap-1 ${performanceTrend.revenue.isUp ? "text-green-400" : "text-red-400"}`}
              >
                {performanceTrend.revenue.isUp ? (
                  <ArrowUp className="w-4 h-4" />
                ) : (
                  <ArrowDown className="w-4 h-4" />
                )}
                <span className="text-sm font-medium">
                  {performanceTrend.revenue.value}
                </span>
              </div>
            </div>
            <div>
              <div className="text-3xl font-bold text-white mb-1">
                {metrics.revenue}
              </div>
              <div className="text-sm text-[hsl(var(--ivory))] opacity-80">
                Revenue Generated
              </div>
              <div className="text-xs text-[hsl(var(--gold))] mt-2">
                Above target!
              </div>
            </div>
          </LuxuryCard>

          <LuxuryCard variant="floating" glow="gold">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 rounded-full bg-gradient-to-br from-orange-500 to-red-500">
                <Target className="w-6 h-6 text-white" />
              </div>
              <div
                className={`flex items-center gap-1 ${performanceTrend.success.isUp ? "text-green-400" : "text-red-400"}`}
              >
                {performanceTrend.success.isUp ? (
                  <ArrowUp className="w-4 h-4" />
                ) : (
                  <ArrowDown className="w-4 h-4" />
                )}
                <span className="text-sm font-medium">
                  {performanceTrend.success.value}
                </span>
              </div>
            </div>
            <div>
              <div className="text-3xl font-bold text-white mb-1">
                {metrics.campaignSuccess}
              </div>
              <div className="text-sm text-[hsl(var(--ivory))] opacity-80">
                Success Rate
              </div>
              <div className="text-xs text-[hsl(var(--gold))] mt-2">
                Excellent!
              </div>
            </div>
          </LuxuryCard>
        </div>

        {/* Quick Actions Grid */}
        <div className="mb-8">
          <h2 className="text-xl font-heading text-white mb-4">
            Quick Actions
          </h2>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {quickActions.map((action) => {
              const Icon = action.icon;
              return (
                <Link key={action.id} href={action.href}>
                  <button className="w-full p-6 rounded-xl bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] hover:border-[hsl(var(--gold)/0.5)] transition-all group">
                    <div
                      className={`p-3 rounded-lg bg-gradient-to-br ${action.color} w-fit mx-auto mb-3 group-hover:scale-110 transition-transform`}
                    >
                      <Icon className="w-6 h-6 text-white" />
                    </div>
                    <div className="text-white font-medium mb-1">
                      {action.title}
                    </div>
                    <div className="text-xs text-[hsl(var(--ivory))] opacity-70">
                      {action.description}
                    </div>
                  </button>
                </Link>
              );
            })}
          </div>
        </div>

        {/* Active Campaigns - Simple View */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2">
            <LuxuryCard variant="obsidian" glow="gold">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-xl font-heading text-white">
                  Your Active Campaigns
                </h3>
                <Link href="/campaigns/new">
                  <GoldenButton
                    size="sm"
                    variant="obsidian"
                    icon={<Plus className="w-4 h-4" />}
                  >
                    New Campaign
                  </GoldenButton>
                </Link>
              </div>

              <div className="space-y-4">
                {mockCampaigns.map((campaign) => (
                  <div
                    key={campaign.id}
                    className="p-4 bg-[hsl(var(--onyx))] rounded-xl border border-[hsl(var(--carbon))] hover:border-[hsl(var(--gold)/0.3)] transition-all"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div
                          className={`w-2 h-2 rounded-full ${
                            campaign.status === "active"
                              ? "bg-green-400"
                              : campaign.status === "paused"
                                ? "bg-yellow-400"
                                : "bg-gray-400"
                          }`}
                        />
                        <h4 className="font-medium text-white">
                          {campaign.name}
                        </h4>
                        <span className="text-xs px-2 py-1 bg-[hsl(var(--carbon))] rounded-full text-[hsl(var(--ivory))]">
                          {campaign.type}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        <button className="p-1 hover:bg-[hsl(var(--carbon))] rounded transition-all">
                          {campaign.status === "active" ? (
                            <Pause className="w-4 h-4 text-[hsl(var(--ivory))]" />
                          ) : (
                            <Play className="w-4 h-4 text-[hsl(var(--ivory))]" />
                          )}
                        </button>
                        <button className="p-1 hover:bg-[hsl(var(--carbon))] rounded transition-all">
                          <Edit2 className="w-4 h-4 text-[hsl(var(--ivory))]" />
                        </button>
                        <button className="p-1 hover:bg-[hsl(var(--carbon))] rounded transition-all">
                          <Copy className="w-4 h-4 text-[hsl(var(--ivory))]" />
                        </button>
                      </div>
                    </div>

                    {/* Visual Performance Bar */}
                    <div className="mb-3">
                      <div className="flex items-center justify-between text-sm mb-1">
                        <span className="text-[hsl(var(--ivory))] opacity-80">
                          Performance
                        </span>
                        <span className="text-[hsl(var(--gold))]">
                          {campaign.performance}%
                        </span>
                      </div>
                      <div className="w-full h-2 bg-[hsl(var(--carbon))] rounded-full overflow-hidden">
                        <div
                          className={`h-full transition-all ${
                            campaign.performance >= 80
                              ? "bg-gradient-to-r from-green-400 to-emerald-400"
                              : campaign.performance >= 60
                                ? "bg-gradient-to-r from-yellow-400 to-orange-400"
                                : "bg-gradient-to-r from-red-400 to-pink-400"
                          }`}
                          style={{ width: `${campaign.performance}%` }}
                        />
                      </div>
                    </div>

                    {/* Simple Metrics */}
                    <div className="grid grid-cols-4 gap-4 text-center">
                      <div>
                        <div className="text-xs text-[hsl(var(--ivory))] opacity-60 mb-1">
                          Spent
                        </div>
                        <div className="text-sm font-medium text-white">
                          ${(campaign.spent / 1000).toFixed(1)}k
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-[hsl(var(--ivory))] opacity-60 mb-1">
                          Clicks
                        </div>
                        <div className="text-sm font-medium text-white">
                          {(campaign.clicks / 1000).toFixed(1)}k
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-[hsl(var(--ivory))] opacity-60 mb-1">
                          Conversions
                        </div>
                        <div className="text-sm font-medium text-white">
                          {campaign.conversions}
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-[hsl(var(--ivory))] opacity-60 mb-1">
                          CTR
                        </div>
                        <div className="text-sm font-medium text-white">
                          {(
                            (campaign.clicks / campaign.impressions) *
                            100
                          ).toFixed(1)}
                          %
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-4 text-center">
                <Link href="/campaigns">
                  <button className="text-sm text-[hsl(var(--gold))] hover:text-[hsl(var(--champagne-gold))] transition-colors">
                    View all campaigns →
                  </button>
                </Link>
              </div>
            </LuxuryCard>
          </div>

          {/* AI Assistant & Tips */}
          <div className="space-y-6">
            {/* AI Recommendations */}
            <LuxuryCard variant="midnight" glow="platinum">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-gradient-to-br from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] rounded-lg">
                  <Sparkles className="w-5 h-5 text-[hsl(var(--obsidian))]" />
                </div>
                <h3 className="text-lg font-heading text-white">
                  AI Recommendations
                </h3>
              </div>

              <div className="space-y-3">
                <div className="p-3 bg-[hsl(var(--onyx))] rounded-lg border-l-4 border-green-400">
                  <div className="flex items-start gap-2">
                    <CheckCircle className="w-4 h-4 text-green-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <div className="text-sm font-medium text-white mb-1">
                        Increase Budget
                      </div>
                      <div className="text-xs text-[hsl(var(--ivory))] opacity-70">
                        {
                          "Your Summer Sale campaign is performing 20% above average. Consider increasing budget by $500."
                        }
                      </div>
                    </div>
                  </div>
                </div>

                <div className="p-3 bg-[hsl(var(--onyx))] rounded-lg border-l-4 border-yellow-400">
                  <div className="flex items-start gap-2">
                    <AlertCircle className="w-4 h-4 text-yellow-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <div className="text-sm font-medium text-white mb-1">
                        Optimize Audience
                      </div>
                      <div className="text-xs text-[hsl(var(--ivory))] opacity-70">
                        {
                          "Brand Awareness campaign could reach 40% more people with lookalike audiences."
                        }
                      </div>
                    </div>
                  </div>
                </div>

                <div className="p-3 bg-[hsl(var(--onyx))] rounded-lg border-l-4 border-blue-400">
                  <div className="flex items-start gap-2">
                    <Clock className="w-4 h-4 text-blue-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <div className="text-sm font-medium text-white mb-1">
                        Best Time to Post
                      </div>
                      <div className="text-xs text-[hsl(var(--ivory))] opacity-70">
                        {
                          "Your audience is most active Tuesday-Thursday, 2-4 PM."
                        }
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="mt-4">
                <GoldenButton size="sm" variant="marble" className="w-full">
                  <Zap className="w-4 h-4 mr-2" />
                  Apply All Suggestions
                </GoldenButton>
              </div>
            </LuxuryCard>

            {/* Learning Center */}
            <LuxuryCard variant="obsidian" glow="gold">
              <div className="flex items-center gap-3 mb-4">
                <Award className="w-5 h-5 text-[hsl(var(--gold))]" />
                <h3 className="text-lg font-heading text-white">Quick Tips</h3>
              </div>

              <div className="space-y-3">
                <div className="flex items-center gap-3 p-3 bg-[hsl(var(--onyx))] rounded-lg cursor-pointer hover:bg-[hsl(var(--carbon))] transition-all">
                  <span className="text-2xl">📈</span>
                  <div className="flex-1">
                    <div className="text-sm text-white">How to improve CTR</div>
                    <div className="text-xs text-[hsl(var(--ivory))] opacity-60">
                      2 min read
                    </div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-[hsl(var(--ivory))]" />
                </div>

                <div className="flex items-center gap-3 p-3 bg-[hsl(var(--onyx))] rounded-lg cursor-pointer hover:bg-[hsl(var(--carbon))] transition-all">
                  <span className="text-2xl">🎯</span>
                  <div className="flex-1">
                    <div className="text-sm text-white">
                      Audience targeting basics
                    </div>
                    <div className="text-xs text-[hsl(var(--ivory))] opacity-60">
                      3 min read
                    </div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-[hsl(var(--ivory))]" />
                </div>

                <div className="flex items-center gap-3 p-3 bg-[hsl(var(--onyx))] rounded-lg cursor-pointer hover:bg-[hsl(var(--carbon))] transition-all">
                  <span className="text-2xl">💡</span>
                  <div className="flex-1">
                    <div className="text-sm text-white">
                      Creative best practices
                    </div>
                    <div className="text-xs text-[hsl(var(--ivory))] opacity-60">
                      4 min read
                    </div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-[hsl(var(--ivory))]" />
                </div>
              </div>
            </LuxuryCard>
          </div>
        </div>
      </div>
    </div>
  );
}
