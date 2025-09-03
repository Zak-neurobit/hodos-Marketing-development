'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { 
  TrendingUp, 
  DollarSign, 
  Scale, 
  Shield, 
  Users, 
  Zap,
  BarChart3,
  AlertTriangle,
  CheckCircle,
  Clock,
  Target,
  Briefcase,
  Network,
  Radio,
  Eye,
  Brain,
  Gavel,
  LineChart,
  Building,
  Phone,
  Mail,
  Calendar,
  FileText,
  Globe,
  Settings,
  RefreshCw,
  Activity
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import RevenueIntelligence from '@/components/dashboard/RevenueIntelligence'
import LegalIntegrationHub from '@/components/dashboard/LegalIntegrationHub'
import ClientLifecycleManagement from '@/components/dashboard/ClientLifecycleManagement'
import AdvancedMarketingChannels from '@/components/dashboard/AdvancedMarketingChannels'
import PerformanceAnalytics from '@/components/dashboard/PerformanceAnalytics'

interface RevenueMetrics {
  predictedCaseValue: number
  confidenceScore: number
  contingencyFeeOptimized: number
  settlementForecast: number
  portfolioValue: number
  profitMarginPrimary: number
  profitMarginSecondary: number
  revenueOpportunities: number
}

interface IntegrationStatus {
  platform: string
  status: 'connected' | 'syncing' | 'error' | 'disconnected'
  lastSync: string
  recordCount: number
  health: 'excellent' | 'good' | 'warning' | 'critical'
}

interface ComplianceAlert {
  id: string
  type: 'advertising' | 'ethics' | 'trust_account' | 'professional_liability'
  severity: 'low' | 'medium' | 'high' | 'critical'
  state: string
  description: string
  deadline: string
  status: 'pending' | 'in_progress' | 'resolved'
}

interface ClientMetrics {
  activeClients: number
  retentionRate: number
  referralRate: number
  satisfactionScore: number
  lifetimeValue: number
  acquisitionCost: number
  expertWitnessBookings: number
}

interface MarketingChannelData {
  channel: string
  spend: number
  roi: number
  conversions: number
  cpa: number
  status: 'active' | 'paused' | 'optimizing'
  trend: 'up' | 'down' | 'stable'
}

export default function ComprehensiveDashboard() {
  const router = useRouter()
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('revenue')
  
  // Mock data - in real implementation, these would come from APIs
  const [revenueMetrics] = useState<RevenueMetrics>({
    predictedCaseValue: 2847500,
    confidenceScore: 87,
    contingencyFeeOptimized: 36.5,
    settlementForecast: 1924000,
    portfolioValue: 14250000,
    profitMarginPrimary: 42.3,
    profitMarginSecondary: 28.7,
    revenueOpportunities: 23
  })

  const [integrations] = useState<IntegrationStatus[]>([
    { platform: 'Clio', status: 'connected', lastSync: '2 minutes ago', recordCount: 15420, health: 'excellent' },
    { platform: 'MyCase', status: 'syncing', lastSync: 'Now', recordCount: 8934, health: 'good' },
    { platform: 'PracticePanther', status: 'connected', lastSync: '5 minutes ago', recordCount: 12567, health: 'excellent' },
    { platform: 'TimeSolv', status: 'error', lastSync: '2 hours ago', recordCount: 3421, health: 'critical' },
    { platform: 'LawPay', status: 'connected', lastSync: '1 minute ago', recordCount: 9876, health: 'good' },
    { platform: 'SmokeBall', status: 'connected', lastSync: '3 minutes ago', recordCount: 7654, health: 'excellent' }
  ])

  const [complianceAlerts] = useState<ComplianceAlert[]>([
    {
      id: '1',
      type: 'advertising',
      severity: 'high',
      state: 'California',
      description: 'Ad copy review required for new billboard campaign',
      deadline: '2025-09-05',
      status: 'pending'
    },
    {
      id: '2',
      type: 'trust_account',
      severity: 'medium',
      state: 'New York',
      description: 'Monthly trust account reconciliation due',
      deadline: '2025-09-08',
      status: 'in_progress'
    },
    {
      id: '3',
      type: 'ethics',
      severity: 'low',
      state: 'Texas',
      description: 'CLE credit requirement tracking',
      deadline: '2025-12-31',
      status: 'pending'
    }
  ])

  const [clientMetrics] = useState<ClientMetrics>({
    activeClients: 1247,
    retentionRate: 94.2,
    referralRate: 38.7,
    satisfactionScore: 4.8,
    lifetimeValue: 24500,
    acquisitionCost: 892,
    expertWitnessBookings: 156
  })

  const [marketingChannels] = useState<MarketingChannelData[]>([
    { channel: 'Podcast Advertising', spend: 125000, roi: 340, conversions: 89, cpa: 1404, status: 'active', trend: 'up' },
    { channel: 'OTT/CTV', spend: 87500, roi: 280, conversions: 67, cpa: 1306, status: 'active', trend: 'up' },
    { channel: 'Radio Sponsorships', spend: 65000, roi: 220, conversions: 45, cpa: 1444, status: 'active', trend: 'stable' },
    { channel: 'Community Events', spend: 42000, roi: 380, conversions: 78, cpa: 538, status: 'active', trend: 'up' },
    { channel: 'Direct Mail', spend: 78000, roi: 195, conversions: 52, cpa: 1500, status: 'optimizing', trend: 'down' },
    { channel: 'Traditional Media', spend: 156000, roi: 245, conversions: 112, cpa: 1393, status: 'active', trend: 'stable' }
  ])

  useEffect(() => {
    // Check authentication
    const token = localStorage.getItem('access_token')
    if (!token) {
      router.push('/login')
      return
    }

    // Simulate loading
    setTimeout(() => setLoading(false), 1500)
  }, [router])

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'connected': return <CheckCircle className="w-4 h-4 text-green-600" />
      case 'syncing': return <RefreshCw className="w-4 h-4 text-blue-600 animate-spin" />
      case 'error': return <AlertTriangle className="w-4 h-4 text-red-600" />
      case 'disconnected': return <AlertTriangle className="w-4 h-4 text-gray-400" />
      default: return <Clock className="w-4 h-4 text-gray-400" />
    }
  }

  const getHealthColor = (health: string) => {
    switch (health) {
      case 'excellent': return 'bg-green-100 text-green-800'
      case 'good': return 'bg-blue-100 text-blue-800'
      case 'warning': return 'bg-yellow-100 text-yellow-800'
      case 'critical': return 'bg-red-100 text-red-800'
      default: return 'bg-gray-100 text-gray-800'
    }
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'low': return 'bg-green-100 text-green-800'
      case 'medium': return 'bg-yellow-100 text-yellow-800'
      case 'high': return 'bg-orange-100 text-orange-800'
      case 'critical': return 'bg-red-100 text-red-800'
      default: return 'bg-gray-100 text-gray-800'
    }
  }

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'up': return <TrendingUp className="w-4 h-4 text-green-600" />
      case 'down': return <TrendingUp className="w-4 h-4 text-red-600 rotate-180" />
      default: return <Activity className="w-4 h-4 text-gray-600" />
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading comprehensive dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">HODOS Comprehensive Management Interface</h1>
          <p className="text-gray-600">Complete control and insights across your entire legal marketing ecosystem</p>
        </div>

        {/* Navigation Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-6 bg-white p-1 rounded-lg shadow-sm">
            <TabsTrigger value="revenue" className="flex items-center gap-2">
              <DollarSign className="w-4 h-4" />
              Revenue Intelligence
            </TabsTrigger>
            <TabsTrigger value="integrations" className="flex items-center gap-2">
              <Network className="w-4 h-4" />
              Integrations
            </TabsTrigger>
            <TabsTrigger value="compliance" className="flex items-center gap-2">
              <Shield className="w-4 h-4" />
              Compliance
            </TabsTrigger>
            <TabsTrigger value="clients" className="flex items-center gap-2">
              <Users className="w-4 h-4" />
              Client Lifecycle
            </TabsTrigger>
            <TabsTrigger value="marketing" className="flex items-center gap-2">
              <Radio className="w-4 h-4" />
              Marketing Channels
            </TabsTrigger>
            <TabsTrigger value="analytics" className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4" />
              Performance Analytics
            </TabsTrigger>
          </TabsList>

          {/* Revenue Intelligence Tab */}
          <TabsContent value="revenue" className="space-y-6">
            <RevenueIntelligence />
          </TabsContent>

          {/* Legal Software Integrations Tab */}
          <TabsContent value="integrations" className="space-y-6">
            <LegalIntegrationHub />
          </TabsContent>

          {/* Compliance and Risk Management Tab */}
          <TabsContent value="compliance" className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">States Compliant</CardTitle>
                  <Shield className="h-4 w-4 text-green-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">47/50</div>
                  <Progress value={94} className="mt-2" />
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Active Alerts</CardTitle>
                  <AlertTriangle className="h-4 w-4 text-yellow-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{complianceAlerts.length}</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    2 high priority
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Risk Score</CardTitle>
                  <Gavel className="h-4 w-4 text-blue-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-green-600">Low</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    8.2/100 risk index
                  </p>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Compliance Alerts</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {complianceAlerts.map((alert) => (
                    <div key={alert.id} className="flex items-start gap-4 p-4 border rounded-lg">
                      <div className="flex-shrink-0">
                        <Badge className={getSeverityColor(alert.severity)} variant="secondary">
                          {alert.severity}
                        </Badge>
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="font-medium">{alert.state}</h4>
                          <Badge variant="outline">{alert.type.replace('_', ' ')}</Badge>
                        </div>
                        <p className="text-sm text-gray-600 mb-2">{alert.description}</p>
                        <div className="flex items-center gap-4 text-xs text-gray-500">
                          <span>Deadline: {alert.deadline}</span>
                          <span>Status: {alert.status.replace('_', ' ')}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Client Lifecycle Management Tab */}
          <TabsContent value="clients" className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Active Clients</CardTitle>
                  <Users className="h-4 w-4 text-blue-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{clientMetrics.activeClients.toLocaleString()}</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    +12.3% from last month
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Retention Rate</CardTitle>
                  <Target className="h-4 w-4 text-green-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{clientMetrics.retentionRate}%</div>
                  <Progress value={clientMetrics.retentionRate} className="mt-2" />
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Client Satisfaction</CardTitle>
                  <Eye className="h-4 w-4 text-purple-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{clientMetrics.satisfactionScore}/5.0</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    Based on 1,847 reviews
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Expert Witnesses</CardTitle>
                  <Briefcase className="h-4 w-4 text-orange-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{clientMetrics.expertWitnessBookings}</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    Bookings this quarter
                  </p>
                </CardContent>
              </Card>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Client Journey Analytics</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                        <Phone className="w-4 h-4 text-blue-600" />
                      </div>
                      <div>
                        <p className="font-medium">Initial Contact</p>
                        <p className="text-sm text-gray-600">Average response: 4.2 minutes</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                        <Calendar className="w-4 h-4 text-green-600" />
                      </div>
                      <div>
                        <p className="font-medium">Consultation Booked</p>
                        <p className="text-sm text-gray-600">87% conversion rate</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 bg-purple-100 rounded-full flex items-center justify-center">
                        <FileText className="w-4 h-4 text-purple-600" />
                      </div>
                      <div>
                        <p className="font-medium">Case Signed</p>
                        <p className="text-sm text-gray-600">62% of consultations</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Post-Settlement Retention</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Future Legal Needs</span>
                      <span className="text-sm font-medium">34%</span>
                    </div>
                    <Progress value={34} />
                    
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Referral Generation</span>
                      <span className="text-sm font-medium">{clientMetrics.referralRate}%</span>
                    </div>
                    <Progress value={clientMetrics.referralRate} />
                    
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Testimonial Collection</span>
                      <span className="text-sm font-medium">78%</span>
                    </div>
                    <Progress value={78} />
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Advanced Marketing Channels Tab */}
          <TabsContent value="marketing" className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {marketingChannels.map((channel, index) => (
                <Card key={index}>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-base font-medium">{channel.channel}</CardTitle>
                    <div className="flex items-center gap-2">
                      {getTrendIcon(channel.trend)}
                      <Badge 
                        variant={channel.status === 'active' ? 'default' : 'secondary'}
                        className="text-xs"
                      >
                        {channel.status}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      <div className="flex justify-between">
                        <span className="text-sm text-gray-600">Spend</span>
                        <span className="text-sm font-medium">${channel.spend.toLocaleString()}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm text-gray-600">ROI</span>
                        <span className="text-sm font-medium text-green-600">{channel.roi}%</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm text-gray-600">Conversions</span>
                        <span className="text-sm font-medium">{channel.conversions}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm text-gray-600">CPA</span>
                        <span className="text-sm font-medium">${channel.cpa}</span>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Cross-Channel Campaign Orchestration</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-4 bg-purple-50 rounded-lg text-center">
                    <Radio className="w-8 h-8 text-purple-600 mx-auto mb-2" />
                    <h3 className="font-medium">Traditional Media</h3>
                    <p className="text-sm text-gray-600">Radio + TV coordination</p>
                  </div>
                  <div className="p-4 bg-blue-50 rounded-lg text-center">
                    <Globe className="w-8 h-8 text-blue-600 mx-auto mb-2" />
                    <h3 className="font-medium">Digital Integration</h3>
                    <p className="text-sm text-gray-600">OTT/CTV + remarketing</p>
                  </div>
                  <div className="p-4 bg-green-50 rounded-lg text-center">
                    <Users className="w-8 h-8 text-green-600 mx-auto mb-2" />
                    <h3 className="font-medium">Community Outreach</h3>
                    <p className="text-sm text-gray-600">Events + direct mail</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Performance Analytics Tab */}
          <TabsContent value="analytics" className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Overall ROI</CardTitle>
                  <LineChart className="h-4 w-4 text-green-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-green-600">284%</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    +18% from last quarter
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Acquisition Cost</CardTitle>
                  <DollarSign className="h-4 w-4 text-blue-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">${clientMetrics.acquisitionCost}</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    -12% optimization
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Lifetime Value</CardTitle>
                  <Target className="h-4 w-4 text-purple-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">${clientMetrics.lifetimeValue.toLocaleString()}</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    27.5x acquisition cost
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Market Share</CardTitle>
                  <BarChart3 className="h-4 w-4 text-orange-600" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">23.7%</div>
                  <p className="text-xs text-muted-foreground mt-2">
                    Regional leadership
                  </p>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Predictive Analytics & Forecasting</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <h4 className="font-medium mb-3">Next Quarter Projections</h4>
                    <div className="space-y-3">
                      <div className="flex justify-between">
                        <span className="text-sm">New Client Acquisitions</span>
                        <span className="text-sm font-medium">347 ± 23</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm">Revenue Growth</span>
                        <span className="text-sm font-medium text-green-600">+28.4%</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm">Market Expansion</span>
                        <span className="text-sm font-medium">2 new territories</span>
                      </div>
                    </div>
                  </div>
                  <div>
                    <h4 className="font-medium mb-3">Competitive Intelligence</h4>
                    <div className="space-y-3">
                      <div className="flex justify-between">
                        <span className="text-sm">Market Position</span>
                        <Badge variant="secondary" className="text-green-800 bg-green-100">#1 Regional</Badge>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm">Competitive Gap</span>
                        <span className="text-sm font-medium">+142% ahead</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm">Brand Recognition</span>
                        <span className="text-sm font-medium">87% unaided recall</span>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}