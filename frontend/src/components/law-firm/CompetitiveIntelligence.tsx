"use client";

import React, { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  TrendingUp,
  Target,
  Users,
  DollarSign,
  Brain,
  Shield,
  Eye,
  AlertCircle,
  CheckCircle,
  Crosshair,
  Flame,
  Star,
  Crown,
  Sword,
} from "lucide-react";

interface CompetitorData {
  name: string;
  marketShare: number;
  revenue: number;
  agents: number;
  practiceAreas: number;
  aiCapability: number;
  clientSatisfaction: number;
  caseWinRate: number;
  avgCaseValue: number;
  leadGeneration: number;
  conversionRate: number;
  compliance: number;
  status: "leader" | "challenger" | "follower" | "niche";
  strengths: string[];
  weaknesses: string[];
  threats: string[];
  opportunities: string[];
}

const competitorData: CompetitorData[] = [
  {
    name: "HODOS AI",
    marketShare: 34.2,
    revenue: 89700000,
    agents: 70,
    practiceAreas: 15,
    aiCapability: 96,
    clientSatisfaction: 97,
    caseWinRate: 89,
    avgCaseValue: 567000,
    leadGeneration: 15847,
    conversionRate: 23.8,
    compliance: 99.8,
    status: "leader",
    strengths: [
      "70 AI agents working 24/7",
      "96% prediction accuracy",
      "Complete practice area coverage",
      "Real-time compliance monitoring",
      "Ultimate client lifecycle management",
    ],
    weaknesses: ["Premium pricing model", "High complexity for small firms"],
    threats: ["Regulatory changes", "Economic downturn"],
    opportunities: [
      "International expansion",
      "White-label licensing",
      "Enterprise partnerships",
    ],
  },
  {
    name: "LegalTech Pro",
    marketShare: 12.8,
    revenue: 23400000,
    agents: 15,
    practiceAreas: 8,
    aiCapability: 72,
    clientSatisfaction: 84,
    caseWinRate: 76,
    avgCaseValue: 234000,
    leadGeneration: 4567,
    conversionRate: 16.2,
    compliance: 87,
    status: "challenger",
    strengths: ["Established brand", "Lower cost option", "Simple interface"],
    weaknesses: [
      "Limited AI capabilities",
      "Poor prediction accuracy",
      "Basic compliance features",
      "Manual processes",
    ],
    threats: ["HODOS market dominance", "Technology gap widening"],
    opportunities: ["Budget-conscious market", "Small firm segment"],
  },
  {
    name: "Attorney Advisor",
    marketShare: 9.5,
    revenue: 18900000,
    agents: 12,
    practiceAreas: 6,
    aiCapability: 68,
    clientSatisfaction: 81,
    caseWinRate: 72,
    avgCaseValue: 198000,
    leadGeneration: 3456,
    conversionRate: 14.7,
    compliance: 83,
    status: "challenger",
    strengths: [
      "Long market presence",
      "Regional partnerships",
      "Industry connections",
    ],
    weaknesses: [
      "Outdated technology",
      "Limited automation",
      "Poor mobile experience",
      "Slow innovation",
    ],
    threats: ["Technology disruption", "Client expectations rising"],
    opportunities: ["Legacy client base", "Geographic expansion"],
  },
  {
    name: "CaseMax Solutions",
    marketShare: 7.3,
    revenue: 14600000,
    agents: 8,
    practiceAreas: 5,
    aiCapability: 65,
    clientSatisfaction: 79,
    caseWinRate: 69,
    avgCaseValue: 187000,
    leadGeneration: 2890,
    conversionRate: 13.1,
    compliance: 81,
    status: "follower",
    strengths: [
      "Specialized in personal injury",
      "Strong local presence",
      "Competitive pricing",
    ],
    weaknesses: [
      "Limited practice areas",
      "Basic AI features",
      "Manual compliance tracking",
      "Poor scalability",
    ],
    threats: ["Market consolidation", "Regulatory complexity"],
    opportunities: ["Niche specialization", "Local market focus"],
  },
];

const marketIntelligence = {
  totalMarketSize: 2.8, // Billion
  growthRate: 15.7,
  keyTrends: [
    "AI-powered case value prediction becoming standard",
    "Real-time compliance monitoring mandatory",
    "Multi-channel marketing integration essential",
    "Client portal expectations rising",
    "Predictive analytics driving ROI",
  ],
  threatLevel: "low",
  opportunityScore: 94,
};

export default function CompetitiveIntelligence() {
  const [selectedCompetitor, setSelectedCompetitor] = useState(
    competitorData[0],
  );
  const [marketData, setMarketData] = useState(marketIntelligence);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Simulate real-time competitive analysis
  useEffect(() => {
    const interval = setInterval(() => {
      setIsAnalyzing(true);

      // Simulate market data updates
      setMarketData((prev) => ({
        ...prev,
        growthRate: prev.growthRate + (Math.random() - 0.5) * 0.2,
        opportunityScore: Math.max(
          90,
          Math.min(100, prev.opportunityScore + (Math.random() - 0.5) * 2),
        ),
      }));

      setTimeout(() => setIsAnalyzing(false), 1000);
    }, 15000); // Update every 15 seconds

    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case "leader":
        return "bg-gradient-to-r from-yellow-500 to-orange-500 text-white";
      case "challenger":
        return "bg-gradient-to-r from-blue-500 to-purple-500 text-white";
      case "follower":
        return "bg-gradient-to-r from-gray-500 to-gray-600 text-white";
      case "niche":
        return "bg-gradient-to-r from-green-500 to-teal-500 text-white";
      default:
        return "bg-gray-500 text-white";
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "leader":
        return <Crown className="w-5 h-5" />;
      case "challenger":
        return <Sword className="w-5 h-5" />;
      case "follower":
        return <Users className="w-5 h-5" />;
      case "niche":
        return <Target className="w-5 h-5" />;
      default:
        return <Eye className="w-5 h-5" />;
    }
  };

  const hodosData = competitorData[0]; // HODOS is always first

  return (
    <div className="space-y-8">
      {/* Market Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card className="bg-gradient-to-br from-green-500/20 to-blue-500/20 backdrop-blur-xl border-green-500/40">
          <CardContent className="p-6 text-center">
            <DollarSign className="w-12 h-12 text-green-400 mx-auto mb-3" />
            <div className="text-3xl font-bold text-white">
              ${marketData.totalMarketSize}B
            </div>
            <div className="text-green-300 font-semibold">Market Size</div>
            <div className="text-green-200 text-sm mt-2">
              Legal marketing industry
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-purple-500/20 to-pink-500/20 backdrop-blur-xl border-purple-500/40">
          <CardContent className="p-6 text-center">
            <TrendingUp className="w-12 h-12 text-purple-400 mx-auto mb-3" />
            <div className="text-3xl font-bold text-white">
              {marketData.growthRate.toFixed(1)}%
            </div>
            <div className="text-purple-300 font-semibold">Growth Rate</div>
            <div className="text-purple-200 text-sm mt-2">
              YoY market expansion
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-orange-500/20 to-red-500/20 backdrop-blur-xl border-orange-500/40">
          <CardContent className="p-6 text-center">
            <Shield className="w-12 h-12 text-orange-400 mx-auto mb-3" />
            <div className="text-3xl font-bold text-white capitalize">
              {marketData.threatLevel}
            </div>
            <div className="text-orange-300 font-semibold">Threat Level</div>
            <div className="text-orange-200 text-sm mt-2">
              Competitive threats
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-yellow-500/20 to-orange-500/20 backdrop-blur-xl border-yellow-500/40">
          <CardContent className="p-6 text-center">
            <Star className="w-12 h-12 text-yellow-400 mx-auto mb-3" />
            <div className="text-3xl font-bold text-white">
              {marketData.opportunityScore}
            </div>
            <div className="text-yellow-300 font-semibold">Opportunity</div>
            <div className="text-yellow-200 text-sm mt-2">
              Market opportunity score
            </div>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="competitive-analysis" className="space-y-6">
        <TabsList className="grid w-full grid-cols-4 bg-black/20 backdrop-blur-xl border border-white/20">
          <TabsTrigger
            value="competitive-analysis"
            className="text-white data-[state=active]:bg-blue-600"
          >
            Competitive Analysis
          </TabsTrigger>
          <TabsTrigger
            value="market-position"
            className="text-white data-[state=active]:bg-green-600"
          >
            Market Position
          </TabsTrigger>
          <TabsTrigger
            value="swot-analysis"
            className="text-white data-[state=active]:bg-purple-600"
          >
            SWOT Analysis
          </TabsTrigger>
          <TabsTrigger
            value="market-intelligence"
            className="text-white data-[state=active]:bg-orange-600"
          >
            Market Intelligence
          </TabsTrigger>
        </TabsList>

        {/* Competitive Analysis */}
        <TabsContent value="competitive-analysis" className="space-y-6">
          <Card className="bg-black/40 backdrop-blur-xl border-white/20">
            <CardHeader>
              <CardTitle className="text-white flex items-center">
                <Crosshair className="w-6 h-6 mr-2 text-red-400" />
                COMPETITIVE BATTLEGROUND
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Competitor Selection */}
                <div className="space-y-4">
                  <h4 className="text-white font-semibold text-lg">
                    COMPETITOR PROFILES
                  </h4>
                  {competitorData.map((competitor, index) => (
                    <Card
                      key={competitor.name}
                      className={`cursor-pointer transition-all duration-300 ${
                        selectedCompetitor.name === competitor.name
                          ? "bg-blue-600/40 border-blue-400"
                          : "bg-white/10 border-white/20 hover:border-blue-400/50"
                      }`}
                      onClick={() => setSelectedCompetitor(competitor)}
                    >
                      <CardContent className="p-4">
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center">
                            <div
                              className={`px-3 py-1 rounded-full text-sm font-bold ${getStatusColor(competitor.status)} mr-3`}
                            >
                              <div className="flex items-center">
                                {getStatusIcon(competitor.status)}
                                <span className="ml-1">
                                  {competitor.status.toUpperCase()}
                                </span>
                              </div>
                            </div>
                            <div>
                              <div className="text-white font-bold">
                                {competitor.name}
                              </div>
                              <div className="text-gray-400 text-sm">
                                {competitor.marketShare}% market share
                              </div>
                            </div>
                          </div>
                          {index === 0 && (
                            <Badge className="bg-gradient-to-r from-yellow-500 to-orange-500 text-white">
                              <Flame className="w-3 h-3 mr-1" />
                              DOMINANT
                            </Badge>
                          )}
                        </div>

                        <div className="grid grid-cols-3 gap-4 text-sm">
                          <div className="text-center">
                            <div className="text-green-400 font-bold">
                              ${(competitor.revenue / 1000000).toFixed(1)}M
                            </div>
                            <div className="text-gray-400">Revenue</div>
                          </div>
                          <div className="text-center">
                            <div className="text-blue-400 font-bold">
                              {competitor.agents}
                            </div>
                            <div className="text-gray-400">AI Agents</div>
                          </div>
                          <div className="text-center">
                            <div className="text-purple-400 font-bold">
                              {competitor.aiCapability}%
                            </div>
                            <div className="text-gray-400">AI Score</div>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>

                {/* Selected Competitor Details */}
                <div>
                  <h4 className="text-white font-semibold text-lg mb-4">
                    {selectedCompetitor.name} DETAILED ANALYSIS
                  </h4>

                  <Card className="bg-white/10 border-white/20 mb-6">
                    <CardContent className="p-6">
                      <div className="grid grid-cols-2 gap-6">
                        <div className="space-y-4">
                          <div>
                            <div className="flex justify-between items-center mb-2">
                              <span className="text-gray-300 text-sm">
                                Market Share
                              </span>
                              <span className="text-white font-bold">
                                {selectedCompetitor.marketShare}%
                              </span>
                            </div>
                            <Progress
                              value={selectedCompetitor.marketShare}
                              className="h-2"
                            />
                          </div>

                          <div>
                            <div className="flex justify-between items-center mb-2">
                              <span className="text-gray-300 text-sm">
                                AI Capability
                              </span>
                              <span className="text-white font-bold">
                                {selectedCompetitor.aiCapability}%
                              </span>
                            </div>
                            <Progress
                              value={selectedCompetitor.aiCapability}
                              className="h-2"
                            />
                          </div>

                          <div>
                            <div className="flex justify-between items-center mb-2">
                              <span className="text-gray-300 text-sm">
                                Client Satisfaction
                              </span>
                              <span className="text-white font-bold">
                                {selectedCompetitor.clientSatisfaction}%
                              </span>
                            </div>
                            <Progress
                              value={selectedCompetitor.clientSatisfaction}
                              className="h-2"
                            />
                          </div>
                        </div>

                        <div className="space-y-4">
                          <div>
                            <div className="flex justify-between items-center mb-2">
                              <span className="text-gray-300 text-sm">
                                Case Win Rate
                              </span>
                              <span className="text-white font-bold">
                                {selectedCompetitor.caseWinRate}%
                              </span>
                            </div>
                            <Progress
                              value={selectedCompetitor.caseWinRate}
                              className="h-2"
                            />
                          </div>

                          <div>
                            <div className="flex justify-between items-center mb-2">
                              <span className="text-gray-300 text-sm">
                                Conversion Rate
                              </span>
                              <span className="text-white font-bold">
                                {selectedCompetitor.conversionRate}%
                              </span>
                            </div>
                            <Progress
                              value={selectedCompetitor.conversionRate}
                              className="h-2"
                            />
                          </div>

                          <div>
                            <div className="flex justify-between items-center mb-2">
                              <span className="text-gray-300 text-sm">
                                Compliance Score
                              </span>
                              <span className="text-white font-bold">
                                {selectedCompetitor.compliance}%
                              </span>
                            </div>
                            <Progress
                              value={selectedCompetitor.compliance}
                              className="h-2"
                            />
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>

                  {/* Key Metrics Comparison with HODOS */}
                  {selectedCompetitor.name !== "HODOS AI" && (
                    <Card className="bg-gradient-to-r from-red-500/20 to-orange-500/20 border-red-500/40">
                      <CardHeader>
                        <CardTitle className="text-white text-lg">
                          HODOS ADVANTAGE
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          <div className="flex justify-between items-center">
                            <span className="text-white text-sm">
                              Revenue Advantage
                            </span>
                            <span className="text-green-400 font-bold">
                              +
                              {(
                                ((hodosData.revenue -
                                  selectedCompetitor.revenue) /
                                  selectedCompetitor.revenue) *
                                100
                              ).toFixed(0)}
                              %
                            </span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-white text-sm">
                              AI Agents Advantage
                            </span>
                            <span className="text-blue-400 font-bold">
                              +
                              {(
                                ((hodosData.agents -
                                  selectedCompetitor.agents) /
                                  selectedCompetitor.agents) *
                                100
                              ).toFixed(0)}
                              %
                            </span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-white text-sm">
                              Case Value Advantage
                            </span>
                            <span className="text-purple-400 font-bold">
                              +
                              {(
                                ((hodosData.avgCaseValue -
                                  selectedCompetitor.avgCaseValue) /
                                  selectedCompetitor.avgCaseValue) *
                                100
                              ).toFixed(0)}
                              %
                            </span>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Market Position */}
        <TabsContent value="market-position" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <Card className="bg-black/40 backdrop-blur-xl border-white/20">
              <CardHeader>
                <CardTitle className="text-white flex items-center">
                  <Crown className="w-6 h-6 mr-2 text-yellow-400" />
                  MARKET LEADERSHIP POSITION
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-6">
                  <div className="text-center p-6 bg-gradient-to-r from-yellow-500/20 to-orange-500/20 rounded-lg border border-yellow-500/40">
                    <Crown className="w-16 h-16 text-yellow-400 mx-auto mb-4" />
                    <div className="text-4xl font-bold text-white mb-2">
                      MARKET LEADER
                    </div>
                    <div className="text-yellow-300 text-lg">
                      Dominating 34.2% Market Share
                    </div>
                    <div className="text-yellow-200 text-sm mt-2">
                      2.7x larger than nearest competitor
                    </div>
                  </div>

                  <div className="space-y-4">
                    <h4 className="text-white font-semibold">
                      LEADERSHIP METRICS
                    </h4>
                    {[
                      {
                        name: "Revenue Leadership",
                        value: 283,
                        unit: "% ahead",
                      },
                      {
                        name: "Technology Advantage",
                        value: 366,
                        unit: "% more agents",
                      },
                      {
                        name: "Innovation Lead",
                        value: 96,
                        unit: "% AI accuracy",
                      },
                      {
                        name: "Client Satisfaction",
                        value: 97,
                        unit: "% rating",
                      },
                      {
                        name: "Market Capture",
                        value: 23,
                        unit: "% YoY growth",
                      },
                    ].map((metric, index) => (
                      <div
                        key={index}
                        className="flex justify-between items-center p-3 bg-white/10 rounded-lg"
                      >
                        <span className="text-white">{metric.name}</span>
                        <div className="text-right">
                          <div className="text-green-400 font-bold">
                            {metric.value}
                          </div>
                          <div className="text-gray-400 text-xs">
                            {metric.unit}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-black/40 backdrop-blur-xl border-white/20">
              <CardHeader>
                <CardTitle className="text-white flex items-center">
                  <Target className="w-6 h-6 mr-2 text-red-400" />
                  COMPETITIVE POSITIONING MAP
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="relative h-80 bg-gradient-to-br from-blue-900/20 to-purple-900/20 rounded-lg p-4 border border-white/20">
                  {/* Quadrant Labels */}
                  <div className="absolute top-2 left-2 text-xs text-gray-400">
                    High AI | Low Market Share
                  </div>
                  <div className="absolute top-2 right-2 text-xs text-gray-400">
                    High AI | High Market Share
                  </div>
                  <div className="absolute bottom-2 left-2 text-xs text-gray-400">
                    Low AI | Low Market Share
                  </div>
                  <div className="absolute bottom-2 right-2 text-xs text-gray-400">
                    Low AI | High Market Share
                  </div>

                  {/* Axis Lines */}
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-full h-px bg-white/20"></div>
                  </div>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="h-full w-px bg-white/20"></div>
                  </div>

                  {/* Competitors positioned on the map */}
                  {competitorData.map((competitor) => {
                    const x = (competitor.marketShare / 50) * 100; // Scale to percentage
                    const y = 100 - (competitor.aiCapability / 100) * 100; // Invert Y axis

                    return (
                      <div
                        key={competitor.name}
                        className="absolute transform -translate-x-1/2 -translate-y-1/2"
                        style={{ left: `${x}%`, top: `${y}%` }}
                      >
                        <div
                          className={`p-2 rounded-full border-2 ${
                            competitor.name === "HODOS AI"
                              ? "bg-gradient-to-r from-yellow-500 to-orange-500 border-yellow-300"
                              : "bg-white/20 border-white/40"
                          }`}
                        >
                          <div className="text-xs text-white font-bold text-center min-w-12">
                            {competitor.name.split(" ")[0]}
                          </div>
                        </div>
                      </div>
                    );
                  })}

                  {/* HODOS Dominance Circle */}
                  <div className="absolute top-4 right-4">
                    <div className="p-4 bg-gradient-to-r from-yellow-500/30 to-orange-500/30 rounded-full border border-yellow-500/50">
                      <Flame className="w-8 h-8 text-yellow-400" />
                    </div>
                    <div className="text-center mt-2">
                      <div className="text-yellow-400 font-bold text-sm">
                        DOMINATION
                      </div>
                      <div className="text-yellow-300 text-xs">ZONE</div>
                    </div>
                  </div>
                </div>

                <div className="mt-4 text-center">
                  <div className="text-yellow-400 font-bold">
                    HODOS positioned in the LEADER quadrant
                  </div>
                  <div className="text-gray-300 text-sm">
                    High AI capability + High market share = Market domination
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* SWOT Analysis */}
        <TabsContent value="swot-analysis" className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Strengths */}
            <Card className="bg-gradient-to-br from-green-500/20 to-emerald-500/20 backdrop-blur-xl border-green-500/40">
              <CardHeader>
                <CardTitle className="text-white flex items-center">
                  <CheckCircle className="w-6 h-6 mr-2 text-green-400" />
                  STRENGTHS
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {hodosData.strengths.map((strength, index) => (
                    <div
                      key={index}
                      className="flex items-center p-3 bg-green-500/20 rounded-lg"
                    >
                      <CheckCircle className="w-5 h-5 text-green-400 mr-3 flex-shrink-0" />
                      <span className="text-white text-sm">{strength}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Weaknesses */}
            <Card className="bg-gradient-to-br from-red-500/20 to-pink-500/20 backdrop-blur-xl border-red-500/40">
              <CardHeader>
                <CardTitle className="text-white flex items-center">
                  <AlertCircle className="w-6 h-6 mr-2 text-red-400" />
                  WEAKNESSES
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {hodosData.weaknesses.map((weakness, index) => (
                    <div
                      key={index}
                      className="flex items-center p-3 bg-red-500/20 rounded-lg"
                    >
                      <AlertCircle className="w-5 h-5 text-red-400 mr-3 flex-shrink-0" />
                      <span className="text-white text-sm">{weakness}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Opportunities */}
            <Card className="bg-gradient-to-br from-blue-500/20 to-cyan-500/20 backdrop-blur-xl border-blue-500/40">
              <CardHeader>
                <CardTitle className="text-white flex items-center">
                  <TrendingUp className="w-6 h-6 mr-2 text-blue-400" />
                  OPPORTUNITIES
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {hodosData.opportunities.map((opportunity, index) => (
                    <div
                      key={index}
                      className="flex items-center p-3 bg-blue-500/20 rounded-lg"
                    >
                      <TrendingUp className="w-5 h-5 text-blue-400 mr-3 flex-shrink-0" />
                      <span className="text-white text-sm">{opportunity}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Threats */}
            <Card className="bg-gradient-to-br from-yellow-500/20 to-orange-500/20 backdrop-blur-xl border-yellow-500/40">
              <CardHeader>
                <CardTitle className="text-white flex items-center">
                  <Shield className="w-6 h-6 mr-2 text-yellow-400" />
                  THREATS
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {hodosData.threats.map((threat, index) => (
                    <div
                      key={index}
                      className="flex items-center p-3 bg-yellow-500/20 rounded-lg"
                    >
                      <Shield className="w-5 h-5 text-yellow-400 mr-3 flex-shrink-0" />
                      <span className="text-white text-sm">{threat}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Market Intelligence */}
        <TabsContent value="market-intelligence" className="space-y-6">
          <Card className="bg-black/40 backdrop-blur-xl border-white/20">
            <CardHeader>
              <CardTitle className="text-white flex items-center">
                <Brain className="w-6 h-6 mr-2 text-purple-400" />
                MARKET INTELLIGENCE & TRENDS
                {isAnalyzing && (
                  <div className="ml-4 flex items-center">
                    <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse mr-2" />
                    <span className="text-green-400 text-sm">Analyzing...</span>
                  </div>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                <div>
                  <h4 className="text-white font-semibold text-lg mb-4">
                    KEY MARKET TRENDS
                  </h4>
                  <div className="space-y-3">
                    {marketData.keyTrends.map((trend, index) => (
                      <div
                        key={index}
                        className="flex items-start p-3 bg-white/10 rounded-lg"
                      >
                        <TrendingUp className="w-5 h-5 text-green-400 mr-3 flex-shrink-0 mt-0.5" />
                        <span className="text-white text-sm">{trend}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="space-y-6">
                  <div>
                    <h4 className="text-white font-semibold text-lg mb-4">
                      MARKET DYNAMICS
                    </h4>
                    <div className="space-y-4">
                      <div className="p-4 bg-gradient-to-r from-green-500/20 to-blue-500/20 rounded-lg">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-white font-medium">
                            Market Growth
                          </span>
                          <span className="text-green-400 font-bold">
                            {marketData.growthRate.toFixed(1)}%
                          </span>
                        </div>
                        <Progress
                          value={marketData.growthRate}
                          className="h-2"
                        />
                        <div className="text-sm text-gray-300 mt-2">
                          Accelerating demand for AI-powered legal marketing
                        </div>
                      </div>

                      <div className="p-4 bg-gradient-to-r from-purple-500/20 to-pink-500/20 rounded-lg">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-white font-medium">
                            HODOS Opportunity
                          </span>
                          <span className="text-purple-400 font-bold">
                            {marketData.opportunityScore}/100
                          </span>
                        </div>
                        <Progress
                          value={marketData.opportunityScore}
                          className="h-2"
                        />
                        <div className="text-sm text-gray-300 mt-2">
                          Exceptional positioning for market expansion
                        </div>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="text-white font-semibold text-lg mb-4">
                      COMPETITIVE RECOMMENDATIONS
                    </h4>
                    <div className="space-y-3">
                      <div className="p-3 bg-green-500/20 border border-green-500/40 rounded-lg">
                        <div className="flex items-center mb-1">
                          <CheckCircle className="w-4 h-4 text-green-400 mr-2" />
                          <span className="text-green-300 font-medium text-sm">
                            EXPAND WHITE-LABEL LICENSING
                          </span>
                        </div>
                        <div className="text-white text-xs">
                          Leverage technology advantage for partnership revenue
                        </div>
                      </div>

                      <div className="p-3 bg-blue-500/20 border border-blue-500/40 rounded-lg">
                        <div className="flex items-center mb-1">
                          <Target className="w-4 h-4 text-blue-400 mr-2" />
                          <span className="text-blue-300 font-medium text-sm">
                            INTERNATIONAL MARKETS
                          </span>
                        </div>
                        <div className="text-white text-xs">
                          First-mover advantage in emerging legal tech markets
                        </div>
                      </div>

                      <div className="p-3 bg-purple-500/20 border border-purple-500/40 rounded-lg">
                        <div className="flex items-center mb-1">
                          <Brain className="w-4 h-4 text-purple-400 mr-2" />
                          <span className="text-purple-300 font-medium text-sm">
                            AI MODEL LICENSING
                          </span>
                        </div>
                        <div className="text-white text-xs">
                          Monetize proprietary AI models to other industries
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
