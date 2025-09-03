'use client'

import React, { useState, useEffect } from 'react'
import Link from 'next/link'
import { 
  Brain,
  Zap,
  Shield,
  TrendingUp,
  Users,
  Building2,
  BarChart3,
  Settings,
  Activity,
  DollarSign,
  Scale,
  Briefcase,
  Globe,
  Target,
  AlertTriangle,
  CheckCircle,
  Clock,
  ArrowRight,
  ChevronRight,
  Sparkles,
  Bot,
  Network,
  Gauge,
  Trophy,
  Lock,
  FileText,
  Calendar,
  Phone,
  Mail,
  MessageSquare,
  Radio,
  Tv,
  Headphones,
  MapPin,
  Camera,
  Eye,
  Filter,
  PieChart,
  LineChart,
  Database,
  Cpu,
  Server,
  Cloud,
  Wifi,
  Bell
} from 'lucide-react'

// Types for dashboard data
interface AgentStatus {
  id: string
  name: string
  category: string
  status: 'active' | 'idle' | 'optimizing' | 'error'
  performance: number
  tasksCompleted: number
  revenue_impact: number
}

interface RevenueMetrics {
  total_revenue: number
  predicted_settlement: number
  case_value_accuracy: number
  opportunity_score: number
  portfolio_optimization: number
}

interface IntegrationStatus {
  platform: string
  status: 'connected' | 'syncing' | 'error' | 'setup_required'
  health: number
  last_sync: string
  data_points: number
}

interface MarketingChannel {
  name: string
  platform: string
  status: 'active' | 'paused' | 'optimizing'
  budget: number
  spend: number
  roi: number
  conversions: number
  trend: 'up' | 'down' | 'stable'
}

interface ComplianceAlert {
  id: string
  type: 'ethics' | 'trust_account' | 'advertising' | 'regulatory'
  severity: 'low' | 'medium' | 'high' | 'critical'
  message: string
  state: string
  action_required: boolean
}

const HODOS_MANAGEMENT_CENTER = () => {
  const [agents, setAgents] = useState<AgentStatus[]>([])
  const [revenueMetrics, setRevenueMetrics] = useState<RevenueMetrics | null>(null)
  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([])
  const [marketingChannels, setMarketingChannels] = useState<MarketingChannel[]>([])
  const [complianceAlerts, setComplianceAlerts] = useState<ComplianceAlert[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedCenter, setSelectedCenter] = useState<string | null>(null)

  useEffect(() => {
    // Initialize dashboard data
    loadDashboardData()
  }, [])

  const loadDashboardData = async () => {
    try {
      // Generate comprehensive mock data for all centers
      generateMockAgentData()
      generateMockRevenueMetrics()
      generateMockIntegrations()
      generateMockMarketingChannels()
      generateMockComplianceAlerts()
    } finally {
      setLoading(false)
    }
  }

  const generateMockAgentData = () => {
    const agentCategories = [
      'Revenue Intelligence', 'Marketing Automation', 'Legal Integration', 
      'Compliance Monitoring', 'Client Management', 'Performance Analytics'
    ]
    
    const agentNames = [
      'Case Value Predictor', 'Settlement Forecaster', 'Fee Optimizer', 'Portfolio Analyzer',
      'Facebook Ads Manager', 'Google Ads Optimizer', 'TikTok Campaign Manager', 'LinkedIn Lead Gen',
      'Clio Sync Agent', 'MyCase Integrator', 'PracticePanther Connector', 'Court Calendar Sync',
      'Ethics Monitor', 'Trust Account Auditor', 'Advertising Compliance', 'State Regulatory Tracker',
      'Client Retention Manager', 'Referral Tracker', 'Satisfaction Monitor', 'Communication Hub',
      'ROI Analyzer', 'Performance Tracker', 'Market Intelligence', 'Competitive Analyzer'
    ]

    const mockAgents: AgentStatus[] = agentNames.map((name, index) => ({
      id: `agent_${index}`,
      name,
      category: agentCategories[index % agentCategories.length],
      status: ['active', 'idle', 'optimizing'][Math.floor(Math.random() * 3)] as any,
      performance: 70 + Math.random() * 30,
      tasksCompleted: Math.floor(Math.random() * 500) + 100,
      revenue_impact: Math.floor(Math.random() * 50000) + 10000
    }))

    setAgents(mockAgents)
  }

  const generateMockRevenueMetrics = () => {
    setRevenueMetrics({
      total_revenue: 2847650,
      predicted_settlement: 4200000,
      case_value_accuracy: 94.7,
      opportunity_score: 87.3,
      portfolio_optimization: 91.2
    })
  }

  const generateMockIntegrations = () => {
    const platforms = [
      { platform: 'Clio', health: 98 },
      { platform: 'MyCase', health: 95 },
      { platform: 'PracticePanther', health: 92 },
      { platform: 'Court Calendar API', health: 89 },
      { platform: 'Google Workspace', health: 97 },
      { platform: 'Microsoft Office 365', health: 94 }
    ]

    const mockIntegrations: IntegrationStatus[] = platforms.map(p => ({
      platform: p.platform,
      status: p.health > 95 ? 'connected' : p.health > 85 ? 'syncing' : 'error',
      health: p.health,
      last_sync: new Date(Date.now() - Math.random() * 3600000).toISOString(),
      data_points: Math.floor(Math.random() * 10000) + 1000
    }))

    setIntegrations(mockIntegrations)
  }

  const generateMockMarketingChannels = () => {
    const channels = [
      { name: 'Podcast Advertising', platform: 'Spotify/Apple', budget: 15000 },
      { name: 'Radio Campaigns', platform: 'Local Radio', budget: 25000 },
      { name: 'OTT/Connected TV', platform: 'Streaming', budget: 35000 },
      { name: 'Community Events', platform: 'Local Marketing', budget: 10000 },
      { name: 'Direct Mail', platform: 'USPS', budget: 20000 },
      { name: 'Traditional Media', platform: 'TV/Print', budget: 40000 }
    ]

    const mockChannels: MarketingChannel[] = channels.map(c => ({
      name: c.name,
      platform: c.platform,
      status: ['active', 'paused', 'optimizing'][Math.floor(Math.random() * 3)] as any,
      budget: c.budget,
      spend: c.budget * (0.3 + Math.random() * 0.6),
      roi: 1.2 + Math.random() * 2.8,
      conversions: Math.floor(Math.random() * 100) + 10,
      trend: ['up', 'down', 'stable'][Math.floor(Math.random() * 3)] as any
    }))

    setMarketingChannels(mockChannels)
  }

  const generateMockComplianceAlerts = () => {
    const alerts = [
      { type: 'ethics', severity: 'medium', message: 'Attorney advertising review required for new campaign', state: 'CA', action_required: true },
      { type: 'trust_account', severity: 'low', message: 'Monthly reconciliation completed successfully', state: 'NY', action_required: false },
      { type: 'advertising', severity: 'high', message: 'Ad copy needs disclaimer update per new Florida rules', state: 'FL', action_required: true },
      { type: 'regulatory', severity: 'medium', message: 'New contingency fee regulations in Texas - review needed', state: 'TX', action_required: true }
    ]

    const mockAlerts: ComplianceAlert[] = alerts.map((alert, index) => ({
      id: `alert_${index}`,
      ...alert
    } as ComplianceAlert))

    setComplianceAlerts(mockAlerts)
  }

  const centerConfigs = [
    {
      id: 'revenue-intelligence',
      title: 'AI-Powered Revenue Intelligence Center',
      icon: <Brain className="w-8 h-8" />,
      description: 'Case value predictions, settlement forecasting, and fee optimization',
      color: 'from-purple-500 to-purple-700',
      stats: [
        { label: 'Predicted Revenue', value: '$4.2M', change: '+23%' },
        { label: 'Case Value Accuracy', value: '94.7%', change: '+2.3%' },
        { label: 'Settlement Success Rate', value: '87%', change: '+12%' },
        { label: 'Fee Optimization', value: '91.2%', change: '+5.1%' }
      ]
    },
    {
      id: 'legal-integration',
      title: 'Legal Software Integration Command Center',
      icon: <Building2 className="w-8 h-8" />,
      description: 'Unified control for Clio, MyCase, PracticePanther, and court calendars',
      color: 'from-blue-500 to-blue-700',
      stats: [
        { label: 'Integration Health', value: '96%', change: '+1%' },
        { label: 'Sync Success Rate', value: '99.2%', change: '0%' },
        { label: 'Data Points Processed', value: '847K', change: '+15%' },
        { label: 'Court Deadlines Tracked', value: '1,243', change: '+8%' }
      ]
    },
    {
      id: 'marketing-channels',
      title: 'Advanced Marketing Channels Control Hub',
      icon: <Radio className="w-8 h-8" />,
      description: 'Podcast, radio, OTT/TV, events, direct mail, and traditional media',
      color: 'from-green-500 to-green-700',
      stats: [
        { label: 'Total Ad Spend', value: '$145K', change: '+18%' },
        { label: 'Average ROI', value: '3.2x', change: '+0.4x' },
        { label: 'Active Campaigns', value: '23', change: '+5' },
        { label: 'Conversion Rate', value: '12.8%', change: '+2.1%' }
      ]
    },
    {
      id: 'client-lifecycle',
      title: 'Client Lifecycle Management Center',
      icon: <Users className="w-8 h-8" />,
      description: 'Post-settlement retention, referrals, expert witnesses, and satisfaction',
      color: 'from-orange-500 to-orange-700',
      stats: [
        { label: 'Client Retention Rate', value: '89%', change: '+7%' },
        { label: 'Referral Conversion', value: '34%', change: '+11%' },
        { label: 'Satisfaction Score', value: '4.8/5', change: '+0.2' },
        { label: 'Expert Witness Network', value: '2,847', change: '+156' }
      ]
    },
    {
      id: 'compliance-risk',
      title: 'Compliance and Risk Management Dashboard',
      icon: <Shield className="w-8 h-8" />,
      description: 'Real-time compliance monitoring across all 50 states',
      color: 'from-red-500 to-red-700',
      stats: [
        { label: 'Compliance Score', value: '98.4%', change: '+0.8%' },
        { label: 'Active Alerts', value: '3', change: '-5' },
        { label: 'States Monitored', value: '50', change: '0' },
        { label: 'Risk Level', value: 'Low', change: 'Stable' }
      ]
    },
    {
      id: 'agent-orchestration',
      title: 'Complete Agent Orchestration Center',
      icon: <Bot className="w-8 h-8" />,
      description: 'Visual control of all 70+ AI agents working in coordination',
      color: 'from-cyan-500 to-cyan-700',
      stats: [
        { label: 'Active Agents', value: '67', change: '+3' },
        { label: 'Tasks Completed', value: '12.4K', change: '+24%' },
        { label: 'System Performance', value: '96.8%', change: '+1.2%' },
        { label: 'Revenue Impact', value: '$2.8M', change: '+31%' }
      ]
    },
    {
      id: 'executive-analytics',
      title: 'Executive Performance Analytics',
      icon: <BarChart3 className="w-8 h-8" />,
      description: 'Comprehensive ROI analysis and business intelligence',
      color: 'from-indigo-500 to-indigo-700',
      stats: [
        { label: 'Total ROI', value: '425%', change: '+89%' },
        { label: 'Market Share', value: '23.7%', change: '+4.2%' },
        { label: 'Client Acquisition Cost', value: '$847', change: '-12%' },
        { label: 'Lifetime Value', value: '$47K', change: '+18%' }
      ]
    }
  ]

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
      case 'connected':
        return 'text-green-600 bg-green-100'
      case 'optimizing':
      case 'syncing':
        return 'text-blue-600 bg-blue-100'
      case 'paused':
      case 'idle':
        return 'text-yellow-600 bg-yellow-100'
      case 'error':
        return 'text-red-600 bg-red-100'
      default:
        return 'text-gray-600 bg-gray-100'
    }
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'text-red-800 bg-red-100 border-red-200'
      case 'high':
        return 'text-orange-800 bg-orange-100 border-orange-200'
      case 'medium':
        return 'text-yellow-800 bg-yellow-100 border-yellow-200'
      case 'low':
        return 'text-green-800 bg-green-100 border-green-200'
      default:
        return 'text-gray-800 bg-gray-100 border-gray-200'
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-20 h-20 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-6"></div>
          <div className="space-y-2">
            <h2 className="text-2xl font-bold text-gray-900">Initializing HODOS Management Center</h2>
            <p className="text-gray-600">Loading 70+ AI agents and system integrations...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 lg:px-8">
          <div className="flex items-center justify-between h-20">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-3">
                <div className="w-12 h-12 bg-gradient-to-br from-purple-600 to-blue-600 rounded-xl flex items-center justify-center shadow-lg">
                  <Sparkles className="w-7 h-7 text-white" />
                </div>
                <div>
                  <h1 className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                    HODOS Management Center
                  </h1>
                  <p className="text-sm text-gray-600">Ultimate Law Firm Revenue Intelligence Platform</p>
                </div>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2 bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-medium">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                All Systems Operational
              </div>
              <button className="p-2 text-gray-600 hover:text-gray-900 transition-colors">
                <Bell className="w-5 h-5" />
              </button>
              <button className="p-2 text-gray-600 hover:text-gray-900 transition-colors">
                <Settings className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Dashboard */}
      <main className="max-w-7xl mx-auto px-6 lg:px-8 py-8 space-y-8">
        {/* System Overview Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center">
                <Brain className="w-6 h-6 text-purple-600" />
              </div>
              <span className="text-green-600 text-sm font-medium">+23%</span>
            </div>
            <div className="text-3xl font-bold text-gray-900 mb-2">$4.2M</div>
            <div className="text-gray-600 text-sm">Predicted Revenue</div>
          </div>

          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center">
                <Bot className="w-6 h-6 text-blue-600" />
              </div>
              <span className="text-green-600 text-sm font-medium">67/70</span>
            </div>
            <div className="text-3xl font-bold text-gray-900 mb-2">96.8%</div>
            <div className="text-gray-600 text-sm">Agent Performance</div>
          </div>

          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center">
                <TrendingUp className="w-6 h-6 text-green-600" />
              </div>
              <span className="text-green-600 text-sm font-medium">3.2x</span>
            </div>
            <div className="text-3xl font-bold text-gray-900 mb-2">425%</div>
            <div className="text-gray-600 text-sm">Total ROI</div>
          </div>

          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-red-100 rounded-xl flex items-center justify-center">
                <Shield className="w-6 h-6 text-red-600" />
              </div>
              <span className="text-green-600 text-sm font-medium">98.4%</span>
            </div>
            <div className="text-3xl font-bold text-gray-900 mb-2">3</div>
            <div className="text-gray-600 text-sm">Active Alerts</div>
          </div>
        </div>

        {/* Management Centers Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {centerConfigs.map((center) => (
            <div
              key={center.id}
              className="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden hover:shadow-xl transition-all duration-300 cursor-pointer group"
              onClick={() => setSelectedCenter(selectedCenter === center.id ? null : center.id)}
            >
              {/* Center Header */}
              <div className={`bg-gradient-to-r ${center.color} p-6 text-white`}>
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center space-x-3">
                    {center.icon}
                    <div>
                      <h3 className="text-xl font-bold">{center.title}</h3>
                      <p className="text-white/80 text-sm">{center.description}</p>
                    </div>
                  </div>
                  <ChevronRight 
                    className={`w-6 h-6 transition-transform duration-300 ${
                      selectedCenter === center.id ? 'rotate-90' : 'group-hover:translate-x-1'
                    }`} 
                  />
                </div>
              </div>

              {/* Center Stats */}
              <div className="p-6">
                <div className="grid grid-cols-2 gap-4 mb-4">
                  {center.stats.map((stat, index) => (
                    <div key={index} className="text-center">
                      <div className="text-2xl font-bold text-gray-900 mb-1">{stat.value}</div>
                      <div className="text-sm text-gray-600 mb-1">{stat.label}</div>
                      <div className={`text-xs font-medium ${
                        stat.change.startsWith('+') ? 'text-green-600' : 
                        stat.change.startsWith('-') ? 'text-red-600' : 'text-gray-600'
                      }`}>
                        {stat.change}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Expandable Content */}
                {selectedCenter === center.id && (
                  <div className="border-t border-gray-100 pt-4 mt-4 animate-in slide-in-from-top duration-300">
                    {center.id === 'revenue-intelligence' && (
                      <div className="space-y-4">
                        <h4 className="font-semibold text-gray-900 mb-3">Revenue Intelligence Tools</h4>
                        <div className="grid grid-cols-1 gap-2">
                          <div className="flex items-center justify-between p-3 bg-purple-50 rounded-lg">
                            <span className="text-sm font-medium">Case Value Predictor</span>
                            <span className="text-xs text-purple-600 bg-purple-100 px-2 py-1 rounded">94.7% Accuracy</span>
                          </div>
                          <div className="flex items-center justify-between p-3 bg-purple-50 rounded-lg">
                            <span className="text-sm font-medium">Settlement Forecaster</span>
                            <span className="text-xs text-purple-600 bg-purple-100 px-2 py-1 rounded">Active</span>
                          </div>
                          <div className="flex items-center justify-between p-3 bg-purple-50 rounded-lg">
                            <span className="text-sm font-medium">Fee Optimizer</span>
                            <span className="text-xs text-purple-600 bg-purple-100 px-2 py-1 rounded">+$2.8M Impact</span>
                          </div>
                        </div>
                      </div>
                    )}

                    {center.id === 'agent-orchestration' && (
                      <div className="space-y-4">
                        <h4 className="font-semibold text-gray-900 mb-3">Agent Status Overview</h4>
                        <div className="grid grid-cols-1 gap-2 max-h-40 overflow-y-auto">
                          {agents.slice(0, 6).map((agent) => (
                            <div key={agent.id} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                              <span className="text-xs font-medium text-gray-700 truncate">{agent.name}</span>
                              <span className={`text-xs px-2 py-1 rounded ${getStatusColor(agent.status)}`}>
                                {agent.status}
                              </span>
                            </div>
                          ))}
                        </div>
                        <Link 
                          href="/hodos-management/agents" 
                          className="text-sm text-cyan-600 hover:text-cyan-800 font-medium inline-flex items-center"
                        >
                          View All Agents <ArrowRight className="w-3 h-3 ml-1" />
                        </Link>
                      </div>
                    )}

                    {center.id === 'compliance-risk' && (
                      <div className="space-y-4">
                        <h4 className="font-semibold text-gray-900 mb-3">Recent Compliance Alerts</h4>
                        <div className="space-y-2 max-h-32 overflow-y-auto">
                          {complianceAlerts.slice(0, 3).map((alert) => (
                            <div key={alert.id} className={`p-3 rounded-lg border ${getSeverityColor(alert.severity)}`}>
                              <div className="text-xs font-medium mb-1">{alert.state} - {alert.type.replace('_', ' ').toUpperCase()}</div>
                              <div className="text-xs">{alert.message}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="mt-4 pt-4 border-t border-gray-100">
                      <Link
                        href={`/hodos-management/${center.id}`}
                        className="inline-flex items-center text-sm font-medium text-blue-600 hover:text-blue-800"
                      >
                        Open Full Dashboard
                        <ArrowRight className="w-4 h-4 ml-1" />
                      </Link>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Quick Access Actions */}
        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-6">Quick Access</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
            {[
              { icon: <Target className="w-5 h-5" />, label: 'Case Predictions', color: 'purple' },
              { icon: <Building2 className="w-5 h-5" />, label: 'Integrations', color: 'blue' },
              { icon: <Radio className="w-5 h-5" />, label: 'Marketing', color: 'green' },
              { icon: <Users className="w-5 h-5" />, label: 'Clients', color: 'orange' },
              { icon: <Shield className="w-5 h-5" />, label: 'Compliance', color: 'red' },
              { icon: <BarChart3 className="w-5 h-5" />, label: 'Analytics', color: 'indigo' }
            ].map((action, index) => (
              <button
                key={index}
                className={`p-4 bg-${action.color}-50 hover:bg-${action.color}-100 rounded-xl transition-all duration-200 text-center group`}
              >
                <div className={`w-10 h-10 bg-${action.color}-100 text-${action.color}-600 rounded-lg flex items-center justify-center mx-auto mb-2 group-hover:scale-110 transition-transform`}>
                  {action.icon}
                </div>
                <div className={`text-sm font-medium text-${action.color}-700`}>
                  {action.label}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* System Status Footer */}
        <div className="bg-gradient-to-r from-green-50 to-blue-50 rounded-2xl p-6 border border-green-200">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <CheckCircle className="w-8 h-8 text-green-600" />
              <div>
                <h4 className="font-semibold text-gray-900">All Systems Operational</h4>
                <p className="text-sm text-gray-600">70+ AI agents working seamlessly across all platforms</p>
              </div>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold text-gray-900">99.8%</div>
              <div className="text-sm text-gray-600">Uptime (30 days)</div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default HODOS_MANAGEMENT_CENTER