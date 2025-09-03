'use client'

import React, { useState, useEffect } from 'react'
import {
  Activity,
  BarChart3,
  Brain,
  DollarSign,
  Gavel,
  Users,
  Target,
  TrendingUp,
  Shield,
  Zap,
  Eye,
  Clock,
  AlertCircle,
  CheckCircle,
  ArrowRight,
  Play
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  BarChart,
  LineChart,
  PieChart,
  Bar,
  Line,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from '@/components/ui/chart'

// Mock data for demonstration
const practiceAreas = [
  { name: 'Personal Injury', agents: 14, revenue: 2450000, cases: 1247, color: '#ef4444' },
  { name: 'Family Law', agents: 8, revenue: 1850000, cases: 892, color: '#3b82f6' },
  { name: 'Criminal Defense', agents: 6, revenue: 1250000, cases: 567, color: '#f59e0b' },
  { name: 'Immigration', agents: 12, revenue: 980000, cases: 1456, color: '#10b981' },
  { name: 'Estate Planning', agents: 8, revenue: 1650000, cases: 423, color: '#8b5cf6' },
  { name: 'Business Law', agents: 8, revenue: 2850000, cases: 324, color: '#f97316' },
]

const agentPerformanceData = [
  { name: 'Google Ads', leads: 1247, conversions: 189, roi: 340, cost: 45000, revenue: 198000 },
  { name: 'Facebook Ads', leads: 892, conversions: 145, roi: 285, cost: 38000, revenue: 146300 },
  { name: 'SEO Optimizer', leads: 567, conversions: 98, roi: 450, cost: 12000, revenue: 66000 },
  { name: 'Local SEO', leads: 423, conversions: 87, roi: 520, cost: 8000, revenue: 49600 },
  { name: 'Email Marketing', leads: 756, conversions: 134, roi: 680, cost: 5000, revenue: 39000 },
  { name: 'LinkedIn Ads', leads: 234, conversions: 45, roi: 290, cost: 15000, revenue: 58500 },
]

const revenueProjections = [
  { month: 'Jan', actual: 850000, predicted: 820000, confidence: 92 },
  { month: 'Feb', actual: 920000, predicted: 890000, confidence: 94 },
  { month: 'Mar', actual: 1050000, predicted: 980000, confidence: 89 },
  { month: 'Apr', actual: 1180000, predicted: 1120000, confidence: 91 },
  { month: 'May', actual: 1350000, predicted: 1280000, confidence: 93 },
  { month: 'Jun', actual: null, predicted: 1450000, confidence: 87 },
  { month: 'Jul', actual: null, predicted: 1520000, confidence: 85 },
  { month: 'Aug', actual: null, predicted: 1680000, confidence: 88 },
]

const aiInsights = [
  {
    type: 'Case Value Prediction',
    insight: 'PI cases from Google Ads showing 23% higher settlement values',
    confidence: 94,
    impact: '$340K additional revenue predicted',
    action: 'Increase Google Ads budget by 35%'
  },
  {
    type: 'Lead Quality Score',
    insight: 'Evening form submissions convert 2.3x better than morning',
    confidence: 87,
    impact: '156 additional cases this quarter',
    action: 'Optimize ad scheduling for 6-10pm peak'
  },
  {
    type: 'Settlement Forecasting',
    insight: 'Medical malpractice cases taking 18% longer to settle',
    confidence: 91,
    impact: 'Cash flow delay of $280K',
    action: 'Adjust case acceptance criteria'
  }
]

const competitorComparison = [
  { metric: 'Agent Count', hodos: 56, competitor1: 12, competitor2: 8, competitor3: 15 },
  { metric: 'Practice Areas', hodos: 10, competitor1: 5, competitor2: 4, competitor3: 6 },
  { metric: 'AI Predictions', hodos: 95, competitor1: 60, competitor2: 45, competitor3: 55 },
  { metric: 'ROI Tracking', hodos: 98, competitor1: 70, competitor2: 65, competitor3: 75 },
]

export default function LawFirmShowcase() {
  const [activeDemo, setActiveDemo] = useState<string | null>(null)
  const [realtimeData, setRealtimeData] = useState({
    totalRevenue: 11250000,
    activeCases: 4567,
    averageSettlement: 89500,
    conversionRate: 16.8,
    agentsActive: 56,
  })

  // Simulate real-time data updates
  useEffect(() => {
    const interval = setInterval(() => {
      setRealtimeData(prev => ({
        ...prev,
        totalRevenue: prev.totalRevenue + Math.floor(Math.random() * 5000),
        activeCases: prev.activeCases + Math.floor(Math.random() * 3) - 1,
        conversionRate: prev.conversionRate + (Math.random() - 0.5) * 0.2,
      }))
    }, 3000)

    return () => clearInterval(interval)
  }, [])

  const totalAgents = practiceAreas.reduce((sum, area) => sum + area.agents, 0)
  const totalCases = practiceAreas.reduce((sum, area) => sum + area.cases, 0)
  const totalRevenue = practiceAreas.reduce((sum, area) => sum + area.revenue, 0)

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Hero Section */}
      <div className="relative bg-gradient-to-r from-blue-900 via-blue-800 to-indigo-900 text-white">
        <div className="absolute inset-0 bg-black/20" />
        <div className="relative max-w-7xl mx-auto px-4 py-16">
          <div className="text-center mb-12">
            <div className="flex items-center justify-center mb-6">
              <div className="w-16 h-16 bg-gradient-to-r from-yellow-400 to-orange-500 rounded-2xl flex items-center justify-center mr-4">
                <Gavel className="w-10 h-10 text-white" />
              </div>
              <div>
                <h1 className="text-5xl font-bold mb-2">HODOS AI</h1>
                <p className="text-xl text-blue-200">Law Firm Revenue Intelligence</p>
              </div>
            </div>
            <p className="text-2xl mb-8 text-blue-100 max-w-4xl mx-auto">
              56 AI Agents Working 24/7 to Maximize Your Law Firm's Revenue
            </p>
            <div className="flex flex-wrap justify-center gap-4">
              <Badge variant="secondary" className="bg-green-500/20 text-green-200 px-4 py-2 text-lg">
                <Activity className="w-5 h-5 mr-2" />
                {totalAgents} Agents Active
              </Badge>
              <Badge variant="secondary" className="bg-blue-500/20 text-blue-200 px-4 py-2 text-lg">
                <Target className="w-5 h-5 mr-2" />
                {totalCases.toLocaleString()} Active Cases
              </Badge>
              <Badge variant="secondary" className="bg-purple-500/20 text-purple-200 px-4 py-2 text-lg">
                <DollarSign className="w-5 h-5 mr-2" />
                ${(totalRevenue / 1000000).toFixed(1)}M Revenue
              </Badge>
            </div>
          </div>

          {/* Real-time Executive Dashboard */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-6 mb-8">
            <Card className="bg-white/10 backdrop-blur-sm border-white/20">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-blue-200 text-sm">Total Revenue</p>
                    <p className="text-2xl font-bold text-white">
                      ${(realtimeData.totalRevenue / 1000000).toFixed(2)}M
                    </p>
                  </div>
                  <DollarSign className="w-8 h-8 text-green-400" />
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/10 backdrop-blur-sm border-white/20">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-blue-200 text-sm">Active Cases</p>
                    <p className="text-2xl font-bold text-white">{realtimeData.activeCases.toLocaleString()}</p>
                  </div>
                  <Gavel className="w-8 h-8 text-yellow-400" />
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/10 backdrop-blur-sm border-white/20">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-blue-200 text-sm">Avg Settlement</p>
                    <p className="text-2xl font-bold text-white">${realtimeData.averageSettlement.toLocaleString()}</p>
                  </div>
                  <Target className="w-8 h-8 text-orange-400" />
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/10 backdrop-blur-sm border-white/20">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-blue-200 text-sm">Conversion Rate</p>
                    <p className="text-2xl font-bold text-white">{realtimeData.conversionRate.toFixed(1)}%</p>
                  </div>
                  <TrendingUp className="w-8 h-8 text-green-400" />
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white/10 backdrop-blur-sm border-white/20">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-blue-200 text-sm">AI Agents</p>
                    <p className="text-2xl font-bold text-white">{realtimeData.agentsActive}/56</p>
                  </div>
                  <Brain className="w-8 h-8 text-purple-400" />
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* Main Dashboard */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        <Tabs defaultValue="overview" className="space-y-8">
          <TabsList className="grid w-full grid-cols-6">
            <TabsTrigger value="overview">Executive Overview</TabsTrigger>
            <TabsTrigger value="practice-areas">Practice Areas</TabsTrigger>
            <TabsTrigger value="agents">Agent Orchestra</TabsTrigger>
            <TabsTrigger value="ai-insights">AI Analytics</TabsTrigger>
            <TabsTrigger value="predictions">Predictions</TabsTrigger>
            <TabsTrigger value="competitive">Competitive Edge</TabsTrigger>
          </TabsList>

          {/* Executive Overview */}
          <TabsContent value="overview" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <BarChart3 className="w-6 h-6 mr-2 text-blue-600" />
                    Revenue Attribution by Agent
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ChartContainer config={{}} className="h-80">
                    <BarChart data={agentPerformanceData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                      <YAxis />
                      <ChartTooltip />
                      <Bar dataKey="revenue" fill="#3b82f6" />
                    </BarChart>
                  </ChartContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <TrendingUp className="w-6 h-6 mr-2 text-green-600" />
                    Revenue Forecast vs Actual
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ChartContainer config={{}} className="h-80">
                    <LineChart data={revenueProjections}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="month" />
                      <YAxis />
                      <ChartTooltip />
                      <Line type="monotone" dataKey="actual" stroke="#10b981" strokeWidth={3} name="Actual" />
                      <Line type="monotone" dataKey="predicted" stroke="#3b82f6" strokeWidth={2} strokeDasharray="5 5" name="AI Prediction" />
                    </LineChart>
                  </ChartContainer>
                </CardContent>
              </Card>
            </div>

            {/* AI Insights Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {aiInsights.map((insight, index) => (
                <Card key={index} className="border-l-4 border-l-blue-500">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-lg">{insight.type}</CardTitle>
                      <Badge variant="secondary" className="bg-green-100 text-green-800">
                        {insight.confidence}% confidence
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <p className="text-gray-600 mb-3">{insight.insight}</p>
                    <div className="space-y-2">
                      <div className="flex items-center text-green-600">
                        <TrendingUp className="w-4 h-4 mr-2" />
                        <span className="text-sm font-medium">{insight.impact}</span>
                      </div>
                      <div className="flex items-center text-blue-600">
                        <ArrowRight className="w-4 h-4 mr-2" />
                        <span className="text-sm">{insight.action}</span>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>

          {/* Practice Area Intelligence Centers */}
          <TabsContent value="practice-areas" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
              <Card>
                <CardHeader>
                  <CardTitle>Practice Area Revenue Distribution</CardTitle>
                </CardHeader>
                <CardContent>
                  <ChartContainer config={{}} className="h-80">
                    <PieChart>
                      <Pie
                        data={practiceAreas}
                        dataKey="revenue"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        outerRadius={100}
                      >
                        {practiceAreas.map((area, index) => (
                          <Cell key={index} fill={area.color} />
                        ))}
                      </Pie>
                      <ChartTooltip />
                      <Legend />
                    </PieChart>
                  </ChartContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Agent Allocation by Practice Area</CardTitle>
                </CardHeader>
                <CardContent>
                  <ChartContainer config={{}} className="h-80">
                    <BarChart data={practiceAreas} layout="horizontal">
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis type="number" />
                      <YAxis type="category" dataKey="name" width={120} />
                      <ChartTooltip />
                      <Bar dataKey="agents" fill="#8b5cf6" />
                    </BarChart>
                  </ChartContainer>
                </CardContent>
              </Card>
            </div>

            {/* Practice Area Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {practiceAreas.map((area, index) => (
                <Card key={index} className="hover:shadow-lg transition-shadow">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle className="flex items-center">
                        <div className="w-4 h-4 rounded-full mr-2" style={{ backgroundColor: area.color }} />
                        {area.name}
                      </CardTitle>
                      <Badge variant="outline">{area.agents} agents</Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      <div className="flex justify-between items-center">
                        <span className="text-sm text-gray-600">Revenue</span>
                        <span className="font-semibold">${(area.revenue / 1000000).toFixed(1)}M</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm text-gray-600">Active Cases</span>
                        <span className="font-semibold">{area.cases.toLocaleString()}</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm text-gray-600">Avg Case Value</span>
                        <span className="font-semibold">${Math.round(area.revenue / area.cases).toLocaleString()}</span>
                      </div>
                      <Progress value={(area.revenue / Math.max(...practiceAreas.map(p => p.revenue))) * 100} className="mt-2" />
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>

          {/* Agent Orchestration */}
          <TabsContent value="agents" className="space-y-6">
            <div className="text-center mb-8">
              <h2 className="text-3xl font-bold mb-4">56 AI Agents Working in Perfect Harmony</h2>
              <p className="text-gray-600 text-lg">Real-time coordination across all marketing channels and practice areas</p>
            </div>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Activity className="w-6 h-6 mr-2 text-green-600" />
                  Agent Performance Dashboard
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b">
                        <th className="text-left p-2">Agent</th>
                        <th className="text-left p-2">Leads</th>
                        <th className="text-left p-2">Conversions</th>
                        <th className="text-left p-2">ROI</th>
                        <th className="text-left p-2">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {agentPerformanceData.map((agent, index) => (
                        <tr key={index} className="border-b hover:bg-gray-50">
                          <td className="p-2 font-medium">{agent.name}</td>
                          <td className="p-2">{agent.leads.toLocaleString()}</td>
                          <td className="p-2">{agent.conversions}</td>
                          <td className="p-2">
                            <span className={`font-semibold ${agent.roi > 300 ? 'text-green-600' : 'text-yellow-600'}`}>
                              {agent.roi}%
                            </span>
                          </td>
                          <td className="p-2">
                            <Badge variant="secondary" className="bg-green-100 text-green-800">
                              <CheckCircle className="w-3 h-3 mr-1" />
                              Active
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* AI Analytics Interface */}
          <TabsContent value="ai-insights" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Brain className="w-6 h-6 mr-2 text-purple-600" />
                    AI-Powered Revenue Predictions
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-6">
                    <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                      <div className="flex items-center mb-2">
                        <CheckCircle className="w-5 h-5 text-green-600 mr-2" />
                        <h4 className="font-semibold text-green-800">High-Value Case Identified</h4>
                      </div>
                      <p className="text-green-700">Personal injury case from Google Ads likely to settle for $250K+ based on injury severity and defendant insurance coverage.</p>
                      <div className="mt-2 text-sm text-green-600">Confidence: 94%</div>
                    </div>

                    <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                      <div className="flex items-center mb-2">
                        <Eye className="w-5 h-5 text-blue-600 mr-2" />
                        <h4 className="font-semibold text-blue-800">Lead Quality Optimization</h4>
                      </div>
                      <p className="text-blue-700">Email marketing leads showing 34% higher conversion rate when contacted within 2 hours of submission.</p>
                      <div className="mt-2 text-sm text-blue-600">Recommended Action: Implement automated response triggers</div>
                    </div>

                    <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                      <div className="flex items-center mb-2">
                        <AlertCircle className="w-5 h-5 text-yellow-600 mr-2" />
                        <h4 className="font-semibold text-yellow-800">Budget Reallocation Opportunity</h4>
                      </div>
                      <p className="text-yellow-700">LinkedIn Ads underperforming. Reallocate $15K to Google Ads for 23% ROI improvement.</p>
                      <div className="mt-2 text-sm text-yellow-600">Projected Additional Revenue: $52K</div>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Real-Time Analytics</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Cases Analyzed Today</span>
                    <span className="font-semibold">1,247</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Predictions Generated</span>
                    <span className="font-semibold">589</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Accuracy Rate</span>
                    <span className="font-semibold text-green-600">94.2%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Revenue Impact</span>
                    <span className="font-semibold text-green-600">+$1.2M</span>
                  </div>
                  
                  <div className="pt-4 border-t">
                    <h4 className="font-semibold mb-2">Active AI Models</h4>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs">Case Value Predictor</span>
                        <Badge variant="secondary" className="bg-green-100 text-green-800 text-xs">Running</Badge>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-xs">Settlement Forecaster</span>
                        <Badge variant="secondary" className="bg-green-100 text-green-800 text-xs">Running</Badge>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-xs">Lead Quality Scorer</span>
                        <Badge variant="secondary" className="bg-green-100 text-green-800 text-xs">Running</Badge>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Predictions */}
          <TabsContent value="predictions" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <TrendingUp className="w-6 h-6 mr-2 text-green-600" />
                  6-Month Revenue Forecast
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ChartContainer config={{}} className="h-96">
                  <LineChart data={revenueProjections}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <ChartTooltip />
                    <Line type="monotone" dataKey="actual" stroke="#10b981" strokeWidth={3} name="Actual Revenue" />
                    <Line type="monotone" dataKey="predicted" stroke="#3b82f6" strokeWidth={3} name="AI Prediction" />
                  </LineChart>
                </ChartContainer>
              </CardContent>
            </Card>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Next Month Forecast</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-green-600 mb-2">$1.45M</div>
                  <div className="text-sm text-gray-600 mb-4">87% confidence</div>
                  <Progress value={87} className="mb-2" />
                  <p className="text-sm text-gray-500">Based on current case pipeline and historical settlement patterns</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Case Settlement Probability</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-sm">This Month</span>
                      <span className="font-semibold">68 cases</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Avg Settlement</span>
                      <span className="font-semibold">$89,500</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Total Value</span>
                      <span className="font-semibold text-green-600">$6.09M</span>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Marketing ROI Prediction</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-blue-600 mb-2">340%</div>
                  <div className="text-sm text-gray-600 mb-4">Expected ROI</div>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span>Investment</span>
                      <span>$125K</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Projected Return</span>
                      <span className="text-green-600">$425K</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Competitive Analysis */}
          <TabsContent value="competitive" className="space-y-6">
            <div className="text-center mb-8">
              <h2 className="text-3xl font-bold mb-4">HODOS vs Competition</h2>
              <p className="text-gray-600 text-lg">See why leading law firms choose HODOS over alternatives</p>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Competitive Feature Comparison</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b">
                        <th className="text-left p-3">Feature</th>
                        <th className="text-center p-3 bg-blue-50 font-bold">HODOS</th>
                        <th className="text-center p-3">Competitor A</th>
                        <th className="text-center p-3">Competitor B</th>
                        <th className="text-center p-3">Competitor C</th>
                      </tr>
                    </thead>
                    <tbody>
                      {competitorComparison.map((row, index) => (
                        <tr key={index} className="border-b">
                          <td className="p-3 font-medium">{row.metric}</td>
                          <td className="p-3 text-center bg-blue-50 font-bold text-blue-600">{row.hodos}</td>
                          <td className="p-3 text-center">{row.competitor1}</td>
                          <td className="p-3 text-center">{row.competitor2}</td>
                          <td className="p-3 text-center">{row.competitor3}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Card className="border-2 border-blue-200 bg-blue-50">
                <CardHeader>
                  <CardTitle className="text-center text-blue-800">HODOS Advantage</CardTitle>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-3">
                    <li className="flex items-center">
                      <CheckCircle className="w-5 h-5 text-green-600 mr-2 flex-shrink-0" />
                      <span className="text-sm">56 specialized AI agents</span>
                    </li>
                    <li className="flex items-center">
                      <CheckCircle className="w-5 h-5 text-green-600 mr-2 flex-shrink-0" />
                      <span className="text-sm">Real-time case value predictions</span>
                    </li>
                    <li className="flex items-center">
                      <CheckCircle className="w-5 h-5 text-green-600 mr-2 flex-shrink-0" />
                      <span className="text-sm">10 practice area specializations</span>
                    </li>
                    <li className="flex items-center">
                      <CheckCircle className="w-5 h-5 text-green-600 mr-2 flex-shrink-0" />
                      <span className="text-sm">95% prediction accuracy</span>
                    </li>
                    <li className="flex items-center">
                      <CheckCircle className="w-5 h-5 text-green-600 mr-2 flex-shrink-0" />
                      <span className="text-sm">Complete ROI tracking</span>
                    </li>
                  </ul>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-center">Success Stories</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4 text-sm">
                    <div className="p-3 bg-green-50 rounded-lg">
                      <p className="font-semibold">Morrison & Associates</p>
                      <p className="text-green-700">340% ROI increase in 6 months</p>
                    </div>
                    <div className="p-3 bg-blue-50 rounded-lg">
                      <p className="font-semibold">Phillips Law Group</p>
                      <p className="text-blue-700">$2.1M additional revenue generated</p>
                    </div>
                    <div className="p-3 bg-purple-50 rounded-lg">
                      <p className="font-semibold">Bradley & Smith LLC</p>
                      <p className="text-purple-700">89% improvement in lead conversion</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-center">ROI Calculator</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div>
                      <label className="text-sm text-gray-600">Current Monthly Revenue</label>
                      <input type="number" placeholder="$500,000" className="w-full p-2 border rounded mt-1" />
                    </div>
                    <div>
                      <label className="text-sm text-gray-600">Marketing Budget</label>
                      <input type="number" placeholder="$25,000" className="w-full p-2 border rounded mt-1" />
                    </div>
                    <Button className="w-full bg-blue-600 hover:bg-blue-700">
                      Calculate Potential ROI
                    </Button>
                    <div className="text-center p-3 bg-green-50 rounded-lg">
                      <p className="text-sm text-gray-600">Projected Monthly Increase</p>
                      <p className="text-2xl font-bold text-green-600">$175,000</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>
        </Tabs>

        {/* CTA Section */}
        <div className="mt-12 bg-gradient-to-r from-blue-600 to-purple-600 rounded-xl p-8 text-white text-center">
          <h2 className="text-3xl font-bold mb-4">Ready to Transform Your Law Firm's Revenue?</h2>
          <p className="text-xl mb-6 text-blue-100">
            Join 100+ law firms already using HODOS to maximize their case values and marketing ROI
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Dialog>
              <DialogTrigger asChild>
                <Button size="lg" className="bg-white text-blue-600 hover:bg-gray-100">
                  <Play className="w-5 h-5 mr-2" />
                  Watch Demo
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-4xl">
                <DialogHeader>
                  <DialogTitle>HODOS AI Platform Demo</DialogTitle>
                </DialogHeader>
                <div className="aspect-video bg-gray-900 rounded-lg flex items-center justify-center">
                  <Play className="w-20 h-20 text-white" />
                </div>
              </DialogContent>
            </Dialog>
            <Button size="lg" variant="outline" className="bg-transparent border-white text-white hover:bg-white hover:text-blue-600">
              Schedule Consultation
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}