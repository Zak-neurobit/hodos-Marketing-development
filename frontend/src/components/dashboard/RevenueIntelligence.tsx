"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  Brain,
  Scale,
  Target,
  Briefcase,
  TrendingUp,
  CheckCircle,
  Calculator,
  Calendar,
  Clock,
} from "lucide-react";

interface CasePrediction {
  caseId: string;
  caseType: string;
  client: string;
  predictedValue: number;
  confidenceScore: number;
  timelineMonths: number;
  probabilityWin: number;
  contingencyFeeRecommended: number;
  factors: string[];
}

interface RevenueOpportunity {
  id: string;
  type:
    | "fee_optimization"
    | "case_acceleration"
    | "portfolio_rebalance"
    | "market_expansion";
  title: string;
  description: string;
  potentialRevenue: number;
  effort: "low" | "medium" | "high";
  timeline: string;
  priority: number;
}

export default function RevenueIntelligence() {

  const casePredictions: CasePrediction[] = [
    {
      caseId: "PI-2024-0847",
      caseType: "Personal Injury - Motor Vehicle",
      client: "Rodriguez, Maria",
      predictedValue: 485000,
      confidenceScore: 91,
      timelineMonths: 14,
      probabilityWin: 87,
      contingencyFeeRecommended: 38.5,
      factors: [
        "Severe injuries",
        "Clear liability",
        "High insurance limits",
        "Strong medical evidence",
      ],
    },
    {
      caseId: "PI-2024-0923",
      caseType: "Personal Injury - Slip & Fall",
      client: "Thompson, James",
      predictedValue: 125000,
      confidenceScore: 73,
      timelineMonths: 8,
      probabilityWin: 68,
      contingencyFeeRecommended: 33.3,
      factors: [
        "Property owner negligence",
        "Moderate injuries",
        "Witness testimony available",
      ],
    },
    {
      caseId: "WC-2024-0156",
      caseType: "Workers Compensation",
      client: "Davis Construction LLC",
      predictedValue: 275000,
      confidenceScore: 85,
      timelineMonths: 6,
      probabilityWin: 92,
      contingencyFeeRecommended: 25.0,
      factors: [
        "Clear work-related injury",
        "Employer compliance issues",
        "Medical documentation complete",
      ],
    },
  ];

  const revenueOpportunities: RevenueOpportunity[] = [
    {
      id: "1",
      type: "fee_optimization",
      title: "Optimize Contingency Fees for High-Value Cases",
      description:
        "Increase fees for cases with >$500K predicted value and >85% confidence",
      potentialRevenue: 180000,
      effort: "low",
      timeline: "2 weeks",
      priority: 1,
    },
    {
      id: "2",
      type: "case_acceleration",
      title: "Fast-Track Settlement Strategy",
      description:
        "Implement accelerated settlement process for clear-liability cases",
      potentialRevenue: 95000,
      effort: "medium",
      timeline: "1 month",
      priority: 2,
    },
    {
      id: "3",
      type: "portfolio_rebalance",
      title: "Rebalance Case Portfolio Mix",
      description:
        "Focus intake on higher-margin practice areas based on AI analysis",
      potentialRevenue: 340000,
      effort: "high",
      timeline: "3 months",
      priority: 3,
    },
    {
      id: "4",
      type: "market_expansion",
      title: "Expand into Adjacent Markets",
      description:
        "Enter medical malpractice based on current expertise and market analysis",
      potentialRevenue: 720000,
      effort: "high",
      timeline: "6 months",
      priority: 4,
    },
  ];

  const getEffortColor = (effort: string) => {
    switch (effort) {
      case "low":
        return "bg-green-100 text-green-800";
      case "medium":
        return "bg-yellow-100 text-yellow-800";
      case "high":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case "fee_optimization":
        return <Calculator className="w-4 h-4" />;
      case "case_acceleration":
        return <Clock className="w-4 h-4" />;
      case "portfolio_rebalance":
        return <Scale className="w-4 h-4" />;
      case "market_expansion":
        return <TrendingUp className="w-4 h-4" />;
      default:
        return <Target className="w-4 h-4" />;
    }
  };

  const totalPredictedRevenue = casePredictions.reduce(
    (sum, case_) => sum + case_.predictedValue,
    0,
  );
  const averageConfidence =
    casePredictions.reduce((sum, case_) => sum + case_.confidenceScore, 0) /
    casePredictions.length;
  const totalOpportunityRevenue = revenueOpportunities.reduce(
    (sum, opp) => sum + opp.potentialRevenue,
    0,
  );

  return (
    <div className="space-y-6">
      {/* Key Metrics Dashboard */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">
              Total Portfolio Value
            </CardTitle>
            <Briefcase className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              ${(totalPredictedRevenue / 1000000).toFixed(1)}M
            </div>
            <div className="flex items-center mt-2">
              <Badge variant="secondary" className="text-xs">
                {Math.round(averageConfidence)}% avg confidence
              </Badge>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">
              Revenue Opportunities
            </CardTitle>
            <Target className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              ${(totalOpportunityRevenue / 1000000).toFixed(1)}M
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              {revenueOpportunities.length} identified opportunities
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">
              AI Prediction Accuracy
            </CardTitle>
            <Brain className="h-4 w-4 text-purple-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">94.2%</div>
            <Progress value={94.2} className="mt-2" />
            <p className="text-xs text-muted-foreground mt-2">
              Based on historical data
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">
              Profit Margin Optimization
            </CardTitle>
            <Scale className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">+23.7%</div>
            <p className="text-xs text-muted-foreground mt-2">
              Potential margin improvement
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Case Value Predictions */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Brain className="w-5 h-5 text-purple-600" />
            AI Case Value Predictions
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-2">Case ID</th>
                  <th className="text-left py-2">Client</th>
                  <th className="text-left py-2">Type</th>
                  <th className="text-left py-2">Predicted Value</th>
                  <th className="text-left py-2">Confidence</th>
                  <th className="text-left py-2">Timeline</th>
                  <th className="text-left py-2">Recommended Fee</th>
                </tr>
              </thead>
              <tbody>
                {casePredictions.map((case_, index) => (
                  <tr key={index} className="border-b hover:bg-gray-50">
                    <td className="py-3">
                      <div className="font-mono text-sm">{case_.caseId}</div>
                    </td>
                    <td className="py-3">
                      <div className="font-medium">{case_.client}</div>
                    </td>
                    <td className="py-3">
                      <div className="text-sm">{case_.caseType}</div>
                    </td>
                    <td className="py-3">
                      <div className="font-semibold text-green-600">
                        ${case_.predictedValue.toLocaleString()}
                      </div>
                    </td>
                    <td className="py-3">
                      <div className="flex items-center gap-2">
                        <Progress
                          value={case_.confidenceScore}
                          className="w-16 h-2"
                        />
                        <span className="text-sm font-medium">
                          {case_.confidenceScore}%
                        </span>
                      </div>
                    </td>
                    <td className="py-3">
                      <div className="flex items-center gap-1 text-sm">
                        <Calendar className="w-4 h-4 text-gray-500" />
                        {case_.timelineMonths} months
                      </div>
                    </td>
                    <td className="py-3">
                      <Badge variant="outline" className="font-medium">
                        {case_.contingencyFeeRecommended}%
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Revenue Optimization Opportunities */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Target className="w-5 h-5 text-green-600" />
            Revenue Optimization Opportunities
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {revenueOpportunities
              .sort((a, b) => a.priority - b.priority)
              .map((opportunity) => (
                <div
                  key={opportunity.id}
                  className="p-4 border rounded-lg hover:shadow-md transition-shadow"
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                        {getTypeIcon(opportunity.type)}
                      </div>
                      <div>
                        <h4 className="font-semibold">{opportunity.title}</h4>
                        <p className="text-sm text-gray-600">
                          {opportunity.description}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-lg font-bold text-green-600">
                        +${opportunity.potentialRevenue.toLocaleString()}
                      </div>
                      <div className="text-sm text-gray-500">
                        {opportunity.timeline}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Badge
                        className={getEffortColor(opportunity.effort)}
                        variant="secondary"
                      >
                        {opportunity.effort} effort
                      </Badge>
                      <span className="text-sm text-gray-500">
                        Priority #{opportunity.priority}
                      </span>
                    </div>
                    <button className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition text-sm">
                      Implement Strategy
                    </button>
                  </div>
                </div>
              ))}
          </div>
        </CardContent>
      </Card>

      {/* Settlement Forecasting */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Settlement Timeline Forecast</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                <div>
                  <div className="font-medium">Q1 2025</div>
                  <div className="text-sm text-gray-600">3 cases expected</div>
                </div>
                <div className="text-lg font-bold text-green-600">$847K</div>
              </div>

              <div className="flex justify-between items-center p-3 bg-blue-50 rounded-lg">
                <div>
                  <div className="font-medium">Q2 2025</div>
                  <div className="text-sm text-gray-600">5 cases expected</div>
                </div>
                <div className="text-lg font-bold text-blue-600">$1.2M</div>
              </div>

              <div className="flex justify-between items-center p-3 bg-purple-50 rounded-lg">
                <div>
                  <div className="font-medium">Q3 2025</div>
                  <div className="text-sm text-gray-600">2 cases expected</div>
                </div>
                <div className="text-lg font-bold text-purple-600">$695K</div>
              </div>

              <div className="flex justify-between items-center p-3 bg-orange-50 rounded-lg">
                <div>
                  <div className="font-medium">Q4 2025</div>
                  <div className="text-sm text-gray-600">4 cases expected</div>
                </div>
                <div className="text-lg font-bold text-orange-600">$1.1M</div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Practice Area Profit Analysis</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-sm mb-2">
                  <span>Personal Injury - Motor Vehicle</span>
                  <span className="font-medium">42.3% margin</span>
                </div>
                <Progress value={42.3} className="h-2" />
                <div className="text-xs text-gray-500 mt-1">
                  73% of current caseload
                </div>
              </div>

              <div>
                <div className="flex justify-between text-sm mb-2">
                  <span>Workers Compensation</span>
                  <span className="font-medium">38.1% margin</span>
                </div>
                <Progress value={38.1} className="h-2" />
                <div className="text-xs text-gray-500 mt-1">
                  18% of current caseload
                </div>
              </div>

              <div>
                <div className="flex justify-between text-sm mb-2">
                  <span>Premises Liability</span>
                  <span className="font-medium">35.7% margin</span>
                </div>
                <Progress value={35.7} className="h-2" />
                <div className="text-xs text-gray-500 mt-1">
                  9% of current caseload
                </div>
              </div>

              <div className="pt-3 border-t">
                <div className="flex items-center gap-2 text-sm text-blue-600">
                  <CheckCircle className="w-4 h-4" />
                  <span className="font-medium">
                    Optimization Recommendation:
                  </span>
                </div>
                <p className="text-sm text-gray-600 mt-1">
                  Increase motor vehicle accident intake by 15% to maximize
                  profit margins
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
