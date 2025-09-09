'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { 
  Gavel, 
  Scale, 
  Shield, 
  Users, 
  Brain,
  TrendingUp,
  DollarSign,
  Target,
  Clock,
  ArrowLeft,
  Activity,
  AlertTriangle,
  CheckCircle,
  Eye,
  Sparkles,
  Crown,
  Award,
  Briefcase,
  FileText,
  Phone,
  Mail,
  MapPin,
  Calendar,
  Zap,
  Bot,
  BarChart3,
  PieChart,
  LineChart
} from 'lucide-react'
import { LineChart as RechartsLineChart, Line, AreaChart, Area, BarChart, Bar, PieChart as RechartsPieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

interface LawFirmSpecialty {
  id: string
  name: string
  description: string
  icon: React.ReactNode
  caseValue: string
  successRate: string
  avgSettlement: string
  agents: number
  gradient: string
  status: 'active' | 'growing' | 'optimization'
}

interface CaseMetrics {
  specialty: string
  cases: number
  revenue: number
  successRate: number
  avgValue: number
}

interface PredictiveInsight {
  type: 'opportunity' | 'risk' | 'optimization'
  title: string
  description: string
  impact: string
  confidence: number
}

export default function LawFirmPage() {
  const [selectedSpecialty, setSelectedSpecialty] = useState<string | null>(null)
  const [currentTime, setCurrentTime] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date())
    }, 1000)
    return () => clearInterval(timer)
  }, [])

  const specialties: LawFirmSpecialty[] = [
    {
      id: 'personal-injury',
      name: 'Personal Injury',
      description: 'Advanced case value prediction with medical keyword targeting and settlement forecasting',
      icon: <Gavel className="w-8 h-8" />,
      caseValue: '$2.4M',
      successRate: '94.7%',
      avgSettlement: '$847K',
      agents: 12,
      gradient: 'from-blue-500 to-purple-500',
      status: 'active'
    },
    {
      id: 'criminal-defense',
      name: 'Criminal Defense',
      description: '24/7 emergency response system with urgent case capture and defense strategy optimization',
      icon: <Shield className="w-8 h-8" />,
      caseValue: '$1.8M',
      successRate: '87.3%',
      avgSettlement: '$125K',
      agents: 8,
      gradient: 'from-red-500 to-orange-500',
      status: 'growing'
    },
    {
      id: 'family-law',
      name: 'Family Law',
      description: 'Complete client lifecycle management from divorce proceedings to child custody arrangements',
      icon: <Users className="w-8 h-8" />,
      caseValue: '$1.2M',
      successRate: '91.8%',
      avgSettlement: '$89K',
      agents: 6,
      gradient: 'from-pink-500 to-rose-500',
      status: 'active'
    },
    {
      id: 'immigration',
      name: 'Immigration Law',
      description: 'Multi-language support with cultural sensitivity and crisis response for immigration cases',
      icon: <Scale className="w-8 h-8" />,
      caseValue: '$986K',
      successRate: '89.2%',
      avgSettlement: '$45K',
      agents: 9,
      gradient: 'from-green-500 to-emerald-500',
      status: 'optimization'
    },
    {
      id: 'corporate',
      name: 'Corporate Law',
      description: 'Business legal services with contract optimization and corporate compliance monitoring',
      icon: <Briefcase className="w-8 h-8" />,
      caseValue: '$3.2M',
      successRate: '96.4%',
      avgSettlement: '$234K',
      agents: 7,
      gradient: 'from-indigo-500 to-blue-500',
      status: 'active'
    },
    {
      id: 'estate-planning',
      name: 'Estate Planning',
      description: 'Comprehensive estate planning with probate optimization and healthcare directive automation',
      icon: <Crown className="w-8 h-8" />,
      caseValue: '$1.5M',
      successRate: '98.1%',
      avgSettlement: '$178K',
      agents: 4,
      gradient: 'from-purple-500 to-pink-500',
      status: 'growing'
    }
  ]

  const caseMetrics: CaseMetrics[] = [
    { specialty: 'Personal Injury', cases: 1247, revenue: 2847396, successRate: 94.7, avgValue: 847000 },
    { specialty: 'Criminal Defense', cases: 892, revenue: 1834627, successRate: 87.3, avgValue: 125000 },
    { specialty: 'Family Law', cases: 634, revenue: 1247389, successRate: 91.8, avgValue: 89000 },
    { specialty: 'Immigration', cases: 1089, revenue: 986247, successRate: 89.2, avgValue: 45000 },
    { specialty: 'Corporate', cases: 423, revenue: 3247892, successRate: 96.4, avgValue: 234000 },
    { specialty: 'Estate Planning', cases: 298, revenue: 1534786, successRate: 98.1, avgValue: 178000 }
  ]

  const monthlyData = [
    { month: 'Jan', revenue: 2400000, cases: 234 },
    { month: 'Feb', revenue: 2890000, cases: 289 },
    { month: 'Mar', revenue: 3200000, cases: 324 },
    { month: 'Apr', revenue: 2950000, cases: 298 },
    { month: 'May', revenue: 4100000, cases: 412 },
    { month: 'Jun', revenue: 4850000, cases: 489 }
  ]

  const predictiveInsights: PredictiveInsight[] = [
    {
      type: 'opportunity',
      title: 'PI Case Surge Predicted',
      description: 'Medical malpractice cases expected to increase 23% based on keyword trends',
      impact: '+$2.3M potential revenue',
      confidence: 94
    },
    {
      type: 'optimization',
      title: 'Criminal Defense Efficiency',
      description: 'Emergency response time can be improved by 15% with agent reallocation',
      impact: '15% faster response',
      confidence: 87
    },
    {
      type: 'risk',
      title: 'Family Law Competition',
      description: 'Increased competition detected in divorce case keywords',
      impact: 'Adjust bidding strategy',
      confidence: 76
    }
  ]

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active': return 'text-green-400 bg-green-400/10 border-green-400/20'
      case 'growing': return 'text-blue-400 bg-blue-400/10 border-blue-400/20'
      case 'optimization': return 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20'
      default: return 'text-gray-400 bg-gray-400/10 border-gray-400/20'
    }
  }

  const getInsightIcon = (type: string) => {
    switch (type) {
      case 'opportunity': return <TrendingUp className="w-5 h-5 text-green-400" />
      case 'risk': return <AlertTriangle className="w-5 h-5 text-red-400" />
      case 'optimization': return <Target className="w-5 h-5 text-blue-400" />
      default: return <Brain className="w-5 h-5 text-purple-400" />
    }
  }

  const totalRevenue = caseMetrics.reduce((sum, metric) => sum + metric.revenue, 0)
  const totalCases = caseMetrics.reduce((sum, metric) => sum + metric.cases, 0)
  const avgSuccessRate = caseMetrics.reduce((sum, metric) => sum + metric.successRate, 0) / caseMetrics.length

  return (
    <main className="min-h-screen bg-gradient-to-br from-background via-secondary/5 to-background mission-control-bg">
      {/* Navigation Header */}
      <nav className="sticky top-0 z-50 backdrop-blur-xl bg-background/80 border-b border-border/50">
        <div className="flex items-center justify-between px-6 py-4 max-w-7xl mx-auto">
          <div className="flex items-center space-x-4">
            <Link href="/" className="flex items-center space-x-2 text-muted-foreground hover:text-primary transition-colors">
              <ArrowLeft className="w-5 h-5" />
              <span>Back to Home</span>
            </Link>
          </div>
          <div className="flex items-center space-x-3">
            <div className="relative">
              <div className="w-12 h-12 bg-gradient-to-br from-primary via-yellow-400 to-primary rounded-xl flex items-center justify-center shadow-lg">
                <Scale className="w-7 h-7 text-secondary" />
              </div>
              <div className="absolute -inset-0.5 bg-gradient-to-r from-primary to-yellow-400 rounded-xl opacity-30 blur animate-pulse"></div>
            </div>
            <div>
              <span className="text-2xl font-bold bg-gradient-to-r from-primary to-yellow-400 bg-clip-text text-transparent">
                Law Firm Intelligence
              </span>
              <div className="text-xs text-muted-foreground font-mono">
                {currentTime.toLocaleTimeString()} • All Systems Operational
              </div>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            <Link href="/dashboard" className="text-foreground hover:text-primary transition-colors font-medium">
              Dashboard
            </Link>
            <Link href="/agents" className="bg-gradient-to-r from-primary to-yellow-400 text-secondary px-4 py-2 rounded-lg font-semibold hover:shadow-lg hover:scale-105 transition-all duration-200">
              AI Agents
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Stats */}
      <section className="px-6 py-12 bg-gradient-to-r from-secondary/10 to-primary/10">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-8">
            <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-4">
              Legal <span className="text-primary">Intelligence</span> Platform
            </h1>
            <p className="text-xl text-muted-foreground max-w-3xl mx-auto">
              Advanced AI-powered analytics and case value predictions across all practice areas
            </p>
          </div>
          
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <div className="metric-card rounded-xl p-6 text-center glow-effect">
              <div className="flex items-center justify-center text-green-400 mb-2">
                <DollarSign className="w-8 h-8" />
              </div>
              <div className="text-3xl font-bold text-foreground">${(totalRevenue/1000000).toFixed(1)}M</div>
              <div className="text-sm text-muted-foreground">Total Revenue</div>
            </div>
            <div className="metric-card rounded-xl p-6 text-center glow-effect">
              <div className="flex items-center justify-center text-blue-400 mb-2">
                <Briefcase className="w-8 h-8" />
              </div>
              <div className="text-3xl font-bold text-foreground">{totalCases.toLocaleString()}</div>
              <div className="text-sm text-muted-foreground">Active Cases</div>
            </div>
            <div className="metric-card rounded-xl p-6 text-center glow-effect">
              <div className="flex items-center justify-center text-purple-400 mb-2">
                <Target className="w-8 h-8" />
              </div>
              <div className="text-3xl font-bold text-foreground">{avgSuccessRate.toFixed(1)}%</div>
              <div className="text-sm text-muted-foreground">Success Rate</div>
            </div>
            <div className="metric-card rounded-xl p-6 text-center glow-effect">
              <div className="flex items-center justify-center text-yellow-400 mb-2">
                <Bot className="w-8 h-8" />
              </div>
              <div className="text-3xl font-bold text-foreground">
                {specialties.reduce((sum, spec) => sum + spec.agents, 0)}
              </div>
              <div className="text-sm text-muted-foreground">AI Agents</div>
            </div>
          </div>
        </div>
      </section>

      {/* Practice Area Specializations */}
      <section className="px-6 py-16">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-foreground mb-4">
              Practice Area <span className="text-primary">Specializations</span>
            </h2>
            <p className="text-lg text-muted-foreground">
              AI-powered intelligence for every area of law
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {specialties.map((specialty) => (
              <div 
                key={specialty.id} 
                className="group metric-card rounded-2xl p-8 hover:scale-105 transition-all duration-300 glow-effect cursor-pointer"
                onClick={() => setSelectedSpecialty(specialty.id)}
              >
                <div className="space-y-6">
                  {/* Header */}
                  <div className="flex items-start justify-between">
                    <div className="flex items-center space-x-4">
                      <div className={`p-4 rounded-xl bg-gradient-to-br ${specialty.gradient} text-white shadow-lg`}>
                        {specialty.icon}
                      </div>
                      <div>
                        <h3 className="text-xl font-bold text-foreground group-hover:text-primary transition-colors">
                          {specialty.name}
                        </h3>
                        <div className={`flex items-center space-x-1 px-2 py-1 rounded-full border text-xs font-medium mt-1 ${getStatusColor(specialty.status)}`}>
                          <div className="w-1.5 h-1.5 rounded-full bg-current animate-pulse"></div>
                          <span>{specialty.status}</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Description */}
                  <p className="text-muted-foreground leading-relaxed">
                    {specialty.description}
                  </p>

                  {/* Metrics */}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-gradient-to-br from-green-500/10 to-green-600/10 rounded-lg p-3 border border-green-500/20">
                      <div className="text-sm text-muted-foreground">Case Value</div>
                      <div className="text-lg font-bold text-green-400">{specialty.caseValue}</div>
                    </div>
                    <div className="bg-gradient-to-br from-blue-500/10 to-blue-600/10 rounded-lg p-3 border border-blue-500/20">
                      <div className="text-sm text-muted-foreground">Success Rate</div>
                      <div className="text-lg font-bold text-blue-400">{specialty.successRate}</div>
                    </div>
                    <div className="bg-gradient-to-br from-purple-500/10 to-purple-600/10 rounded-lg p-3 border border-purple-500/20">
                      <div className="text-sm text-muted-foreground">Avg Settlement</div>
                      <div className="text-lg font-bold text-purple-400">{specialty.avgSettlement}</div>
                    </div>
                    <div className="bg-gradient-to-br from-yellow-500/10 to-yellow-600/10 rounded-lg p-3 border border-yellow-500/20">
                      <div className="text-sm text-muted-foreground">AI Agents</div>
                      <div className="text-lg font-bold text-yellow-400">{specialty.agents}</div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Analytics Section */}
      <section className="px-6 py-16 bg-gradient-to-r from-secondary/5 to-primary/5">
        <div className="max-w-7xl mx-auto">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Revenue Trends */}
            <div className="metric-card rounded-2xl p-6 glow-effect">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h3 className="text-xl font-bold text-foreground">Revenue Trends</h3>
                  <p className="text-muted-foreground">Monthly performance across all practice areas</p>
                </div>
                <BarChart3 className="w-6 h-6 text-primary" />
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={monthlyData}>
                    <defs>
                      <linearGradient id="revenueGradient2" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" opacity={0.3} />
                    <XAxis dataKey="month" stroke="hsl(var(--muted-foreground))" />
                    <YAxis stroke="hsl(var(--muted-foreground))" tickFormatter={(value) => `$${(value/1000000).toFixed(1)}M`} />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'hsl(var(--background))', 
                        border: '1px solid hsl(var(--border))',
                        borderRadius: '8px',
                        color: 'hsl(var(--foreground))'
                      }}
                      formatter={(value) => [`$${(Number(value)/1000000).toFixed(2)}M`, 'Revenue']}
                    />
                    <Area 
                      type="monotone" 
                      dataKey="revenue" 
                      stroke="hsl(var(--primary))" 
                      strokeWidth={3}
                      fill="url(#revenueGradient2)" 
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Case Performance */}
            <div className="metric-card rounded-2xl p-6 glow-effect">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h3 className="text-xl font-bold text-foreground">Practice Area Performance</h3>
                  <p className="text-muted-foreground">Success rates by specialty</p>
                </div>
                <PieChart className="w-6 h-6 text-primary" />
              </div>
              <div className="space-y-4">
                {caseMetrics.slice(0, 4).map((metric, index) => (
                  <div key={index} className="flex items-center justify-between p-3 bg-gradient-to-r from-secondary/10 to-primary/5 rounded-lg border border-border/50">
                    <div className="flex items-center space-x-3">
                      <div className={`w-3 h-3 rounded-full ${
                        index === 0 ? 'bg-blue-400' :
                        index === 1 ? 'bg-red-400' :
                        index === 2 ? 'bg-purple-400' : 'bg-green-400'
                      }`}></div>
                      <div>
                        <div className="font-semibold text-foreground text-sm">{metric.specialty}</div>
                        <div className="text-xs text-muted-foreground">{metric.cases} cases</div>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="font-bold text-green-400">{metric.successRate}%</div>
                      <div className="text-xs text-muted-foreground">
                        ${(metric.revenue/1000000).toFixed(1)}M
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* AI Insights */}
      <section className="px-6 py-16">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-foreground mb-4 flex items-center justify-center">
              <Brain className="w-8 h-8 mr-3 text-primary" />
              Predictive <span className="text-primary ml-2">Insights</span>
            </h2>
            <p className="text-lg text-muted-foreground">
              AI-powered recommendations and market intelligence
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {predictiveInsights.map((insight, index) => (
              <div key={index} className="metric-card rounded-2xl p-6 glow-effect group hover:scale-105 transition-all duration-300">
                <div className="space-y-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center space-x-3">
                      {getInsightIcon(insight.type)}
                      <div>
                        <h3 className="font-bold text-foreground group-hover:text-primary transition-colors">
                          {insight.title}
                        </h3>
                        <div className={`text-xs uppercase tracking-wide font-medium ${
                          insight.type === 'opportunity' ? 'text-green-400' :
                          insight.type === 'risk' ? 'text-red-400' : 'text-blue-400'
                        }`}>
                          {insight.type}
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  <p className="text-muted-foreground text-sm leading-relaxed">
                    {insight.description}
                  </p>
                  
                  <div className="flex items-center justify-between pt-4 border-t border-border/50">
                    <div>
                      <div className="text-sm text-muted-foreground">Impact</div>
                      <div className="font-semibold text-primary">{insight.impact}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm text-muted-foreground">Confidence</div>
                      <div className="font-bold text-green-400">{insight.confidence}%</div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="px-6 py-16 bg-gradient-to-br from-primary/20 via-secondary/10 to-primary/20">
        <div className="max-w-4xl mx-auto text-center">
          <div className="space-y-8">
            <div className="inline-flex items-center px-4 py-2 rounded-full bg-primary/20 border border-primary/30">
              <Award className="w-5 h-5 text-primary mr-2" />
              <span className="text-primary font-medium">Legal Intelligence Platform</span>
            </div>
            
            <h2 className="text-4xl md:text-5xl font-bold text-foreground">
              Ready to <span className="text-primary">Revolutionize</span> Your Practice?
            </h2>
            
            <p className="text-xl text-muted-foreground">
              Join the law firms already using HODOS AI to achieve unprecedented growth 
              and case value optimization across all practice areas.
            </p>
            
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link 
                href="/dashboard"
                className="bg-gradient-to-r from-primary to-yellow-400 text-secondary px-8 py-4 rounded-xl font-bold text-lg hover:shadow-2xl hover:scale-105 transition-all duration-300 flex items-center space-x-2"
              >
                <Zap className="w-6 h-6" />
                <span>Launch Platform</span>
              </Link>
              <Link 
                href="/agents"
                className="border-2 border-primary/30 text-primary px-8 py-4 rounded-xl font-bold text-lg hover:bg-primary/10 hover:border-primary transition-all duration-300 flex items-center space-x-2 backdrop-blur-sm"
              >
                <Eye className="w-6 h-6" />
                <span>View AI Agents</span>
              </Link>
            </div>
            
            <div className="flex items-center justify-center space-x-8 text-sm text-muted-foreground">
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-400 mr-2" />
                65 AI Agents
              </div>
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-400 mr-2" />
                Real-Time Analytics
              </div>
              <div className="flex items-center">
                <CheckCircle className="w-4 h-4 text-green-400 mr-2" />
                Predictive Intelligence
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}