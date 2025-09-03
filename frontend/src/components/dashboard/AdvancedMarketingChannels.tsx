'use client'

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  Radio, 
  Tv, 
  Users, 
  Mail, 
  Globe, 
  TrendingUp, 
  Target, 
  Calendar, 
  BarChart3,
  Zap,
  Eye,
  MousePointer,
  DollarSign,
  Activity,
  Settings,
  Play,
  Pause,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  Clock,
  Megaphone,
  MapPin,
  Briefcase
} from 'lucide-react'

interface MarketingChannel {
  id: string
  name: string
  type: 'traditional' | 'digital' | 'community' | 'content'
  status: 'active' | 'paused' | 'optimizing' | 'testing'
  monthlyBudget: number
  actualSpend: number
  impressions: number
  clicks: number
  conversions: number
  leads: number
  clients: number
  roi: number
  cpa: number
  reachRate: number
  frequencyRate: number
  brandLift: number
  lastOptimized: string
  nextAction: string
}

interface CrossChannelCampaign {
  id: string
  name: string
  objective: string
  status: 'active' | 'paused' | 'completed' | 'draft'
  startDate: string
  endDate: string
  totalBudget: number
  actualSpend: number
  channels: string[]
  primaryAudience: string
  messageTheme: string
  kpis: {
    impressions: number
    reach: number
    frequency: number
    leads: number
    clients: number
    brandAwareness: number
  }
  performance: 'exceeding' | 'meeting' | 'below' | 'poor'
}

interface AudienceSegment {
  id: string
  name: string
  size: number
  demographics: {
    ageRange: string
    income: string
    education: string
    location: string
  }
  interests: string[]
  mediaConsumption: {
    primaryChannels: string[]
    peakHours: string
    deviceUsage: string[]
  }
  conversionRate: number
  lifetimeValue: number
  acquisitionCost: number
  preferredMessaging: string[]
}

interface RemarketingFlow {
  id: string
  name: string
  triggerEvent: string
  channels: string[]
  sequence: {
    step: number
    channel: string
    timing: string
    message: string
    conversionRate: number
  }[]
  activeContacts: number
  totalConversions: number
  roi: number
}

export default function AdvancedMarketingChannels() {
  const [selectedCampaign, setSelectedCampaign] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<'overview' | 'optimization' | 'audiences' | 'remarketing'>('overview')

  const marketingChannels: MarketingChannel[] = [
    {
      id: 'podcast',
      name: 'Podcast Advertising',
      type: 'content',
      status: 'active',
      monthlyBudget: 25000,
      actualSpend: 23750,
      impressions: 450000,
      clicks: 2890,
      conversions: 189,
      leads: 156,
      clients: 23,
      roi: 340,
      cpa: 1033,
      reachRate: 68.2,
      frequencyRate: 2.1,
      brandLift: 12.4,
      lastOptimized: '2024-12-15',
      nextAction: 'Test new podcast networks'
    },
    {
      id: 'ottctv',
      name: 'OTT/CTV Advertising',
      type: 'digital',
      status: 'active',
      monthlyBudget: 18000,
      actualSpend: 16890,
      impressions: 325000,
      clicks: 1890,
      conversions: 145,
      leads: 112,
      clients: 18,
      roi: 285,
      cpa: 939,
      reachRate: 72.8,
      frequencyRate: 1.8,
      brandLift: 15.7,
      lastOptimized: '2024-12-20',
      nextAction: 'Expand creative variations'
    },
    {
      id: 'radio',
      name: 'Radio Sponsorships',
      type: 'traditional',
      status: 'optimizing',
      monthlyBudget: 15000,
      actualSpend: 14200,
      impressions: 280000,
      clicks: 0, // Radio doesn't have direct clicks
      conversions: 98,
      leads: 89,
      clients: 15,
      roi: 220,
      cpa: 947,
      reachRate: 45.3,
      frequencyRate: 3.2,
      brandLift: 8.9,
      lastOptimized: '2024-12-18',
      nextAction: 'Test morning vs afternoon slots'
    },
    {
      id: 'community_events',
      name: 'Community Events',
      type: 'community',
      status: 'active',
      monthlyBudget: 8000,
      actualSpend: 7450,
      impressions: 45000,
      clicks: 0, // In-person events
      conversions: 127,
      leads: 98,
      clients: 19,
      roi: 380,
      cpa: 392,
      reachRate: 89.2,
      frequencyRate: 1.0,
      brandLift: 22.1,
      lastOptimized: '2024-12-10',
      nextAction: 'Add health fairs to calendar'
    },
    {
      id: 'direct_mail',
      name: 'Direct Mail',
      type: 'traditional',
      status: 'paused',
      monthlyBudget: 12000,
      actualSpend: 8900,
      impressions: 125000,
      clicks: 0, // Direct mail doesn't have clicks
      conversions: 76,
      leads: 67,
      clients: 8,
      roi: 195,
      cpa: 1113,
      reachRate: 92.1,
      frequencyRate: 1.5,
      brandLift: 4.2,
      lastOptimized: '2024-11-28',
      nextAction: 'Redesign mailer format'
    },
    {
      id: 'traditional_media',
      name: 'Traditional Media',
      type: 'traditional',
      status: 'active',
      monthlyBudget: 22000,
      actualSpend: 20150,
      impressions: 520000,
      clicks: 0, // TV/Print doesn't have direct clicks
      conversions: 143,
      leads: 125,
      clients: 21,
      roi: 245,
      cpa: 959,
      reachRate: 78.4,
      frequencyRate: 2.8,
      brandLift: 18.3,
      lastOptimized: '2024-12-12',
      nextAction: 'Negotiate better TV time slots'
    }
  ]

  const crossChannelCampaigns: CrossChannelCampaign[] = [
    {
      id: '1',
      name: 'Holiday Safety Awareness Campaign',
      objective: 'Drive Q4 personal injury consultations',
      status: 'active',
      startDate: '2024-11-01',
      endDate: '2024-12-31',
      totalBudget: 85000,
      actualSpend: 67200,
      channels: ['Podcast', 'OTT/CTV', 'Radio', 'Community Events'],
      primaryAudience: 'Adults 35-54 with families',
      messageTheme: 'Holiday safety and legal protection',
      kpis: {
        impressions: 1245000,
        reach: 487000,
        frequency: 2.6,
        leads: 342,
        clients: 58,
        brandAwareness: 23.4
      },
      performance: 'exceeding'
    },
    {
      id: '2',
      name: 'New Year Legal Planning',
      objective: 'Generate estate planning and business law leads',
      status: 'draft',
      startDate: '2025-01-02',
      endDate: '2025-02-28',
      totalBudget: 65000,
      actualSpend: 0,
      channels: ['Podcast', 'Direct Mail', 'Community Events'],
      primaryAudience: 'Professionals and business owners 45+',
      messageTheme: 'New year, new legal protection',
      kpis: {
        impressions: 0,
        reach: 0,
        frequency: 0,
        leads: 0,
        clients: 0,
        brandAwareness: 0
      },
      performance: 'meeting'
    }
  ]

  const audienceSegments: AudienceSegment[] = [
    {
      id: 'high_income_professionals',
      name: 'High-Income Professionals',
      size: 145000,
      demographics: {
        ageRange: '35-54',
        income: '$75K-$150K+',
        education: 'College degree or higher',
        location: 'Metropolitan areas'
      },
      interests: ['Financial planning', 'Professional development', 'Family activities'],
      mediaConsumption: {
        primaryChannels: ['Podcast', 'OTT/CTV', 'Professional networks'],
        peakHours: '7-9 AM, 5-7 PM',
        deviceUsage: ['Mobile during commute', 'Connected TV evening']
      },
      conversionRate: 3.4,
      lifetimeValue: 28500,
      acquisitionCost: 1250,
      preferredMessaging: ['Expert advice', 'Time-sensitive', 'Professional credibility']
    },
    {
      id: 'young_families',
      name: 'Young Families',
      size: 89000,
      demographics: {
        ageRange: '28-42',
        income: '$45K-$85K',
        education: 'Some college+',
        location: 'Suburban communities'
      },
      interests: ['Child safety', 'Home ownership', 'Financial security'],
      mediaConsumption: {
        primaryChannels: ['Social media', 'Community events', 'Local radio'],
        peakHours: '6-8 AM, 8-10 PM',
        deviceUsage: ['Mobile throughout day', 'Tablet evening']
      },
      conversionRate: 4.2,
      lifetimeValue: 15600,
      acquisitionCost: 785,
      preferredMessaging: ['Family protection', 'Peace of mind', 'Local community focus']
    },
    {
      id: 'seniors_planning',
      name: 'Seniors & Estate Planning',
      size: 67000,
      demographics: {
        ageRange: '55-75',
        income: '$40K-$100K',
        education: 'Varied',
        location: 'Mixed urban/suburban'
      },
      interests: ['Retirement planning', 'Healthcare', 'Legacy planning'],
      mediaConsumption: {
        primaryChannels: ['Traditional TV', 'Radio', 'Print/Direct mail'],
        peakHours: '9 AM-5 PM',
        deviceUsage: ['TV primary', 'Limited mobile']
      },
      conversionRate: 2.8,
      lifetimeValue: 22000,
      acquisitionCost: 920,
      preferredMessaging: ['Legacy protection', 'Expert guidance', 'Trusted advisor']
    }
  ]

  const remarketingFlows: RemarketingFlow[] = [
    {
      id: '1',
      name: 'Consultation No-Show Recovery',
      triggerEvent: 'Missed consultation appointment',
      channels: ['Email', 'SMS', 'Phone Call'],
      sequence: [
        {
          step: 1,
          channel: 'Email',
          timing: '2 hours after',
          message: 'We missed you - reschedule easily',
          conversionRate: 23.4
        },
        {
          step: 2,
          channel: 'SMS',
          timing: '24 hours after',
          message: 'Quick text - still need legal help?',
          conversionRate: 18.7
        },
        {
          step: 3,
          channel: 'Phone Call',
          timing: '3 days after',
          message: 'Personal outreach call',
          conversionRate: 31.2
        }
      ],
      activeContacts: 67,
      totalConversions: 89,
      roi: 425
    },
    {
      id: '2',
      name: 'Website Visitor Nurture',
      triggerEvent: 'Visited but no form submission',
      channels: ['Display Ads', 'Social Media', 'Email'],
      sequence: [
        {
          step: 1,
          channel: 'Display Ads',
          timing: 'Within 24 hours',
          message: 'Legal questions? Get expert answers',
          conversionRate: 5.8
        },
        {
          step: 2,
          channel: 'Social Media',
          timing: '3 days later',
          message: 'Educational content about legal rights',
          conversionRate: 3.2
        },
        {
          step: 3,
          channel: 'Email',
          timing: '1 week later',
          message: 'Free legal resource download',
          conversionRate: 12.4
        }
      ],
      activeContacts: 1247,
      totalConversions: 156,
      roi: 189
    }
  ]

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active': return <CheckCircle className="w-4 h-4 text-green-600" />
      case 'optimizing': return <RefreshCw className="w-4 h-4 text-blue-600" />
      case 'paused': return <Pause className="w-4 h-4 text-yellow-600" />
      case 'testing': return <Activity className="w-4 h-4 text-purple-600" />
      case 'draft': return <Clock className="w-4 h-4 text-gray-600" />
      default: return <AlertTriangle className="w-4 h-4 text-red-600" />
    }
  }

  const getChannelIcon = (type: string) => {
    switch (type) {
      case 'traditional': return <Radio className="w-5 h-5" />
      case 'digital': return <Globe className="w-5 h-5" />
      case 'community': return <Users className="w-5 h-5" />
      case 'content': return <Megaphone className="w-5 h-5" />
      default: return <Activity className="w-5 h-5" />
    }
  }

  const getPerformanceColor = (performance: string) => {
    switch (performance) {
      case 'exceeding': return 'bg-green-100 text-green-800'
      case 'meeting': return 'bg-blue-100 text-blue-800'
      case 'below': return 'bg-yellow-100 text-yellow-800'
      case 'poor': return 'bg-red-100 text-red-800'
      default: return 'bg-gray-100 text-gray-800'
    }
  }

  const totalBudget = marketingChannels.reduce((sum, channel) => sum + channel.monthlyBudget, 0)
  const totalSpend = marketingChannels.reduce((sum, channel) => sum + channel.actualSpend, 0)
  const totalLeads = marketingChannels.reduce((sum, channel) => sum + channel.leads, 0)
  const totalClients = marketingChannels.reduce((sum, channel) => sum + channel.clients, 0)
  const averageROI = marketingChannels.reduce((sum, channel) => sum + channel.roi, 0) / marketingChannels.length

  return (
    <div className="space-y-6">
      {/* Channel Performance Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Budget</CardTitle>
            <DollarSign className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${(totalBudget / 1000).toFixed(0)}K</div>
            <div className="text-xs text-muted-foreground mt-2">
              ${(totalSpend / 1000).toFixed(0)}K spent ({((totalSpend / totalBudget) * 100).toFixed(1)}%)
            </div>
            <Progress value={(totalSpend / totalBudget) * 100} className="mt-2" />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Leads</CardTitle>
            <Target className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalLeads}</div>
            <p className="text-xs text-muted-foreground mt-2">
              Across all channels
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">New Clients</CardTitle>
            <Users className="h-4 w-4 text-purple-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalClients}</div>
            <p className="text-xs text-muted-foreground mt-2">
              {((totalClients / totalLeads) * 100).toFixed(1)}% conversion
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Average ROI</CardTitle>
            <TrendingUp className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{averageROI.toFixed(0)}%</div>
            <p className="text-xs text-muted-foreground mt-2">
              Strong performance
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Channels</CardTitle>
            <Activity className="h-4 w-4 text-red-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {marketingChannels.filter(c => c.status === 'active').length}
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              of {marketingChannels.length} total
            </p>
          </CardContent>
        </Card>
      </div>

      {/* View Mode Selector */}
      <div className="flex gap-2 mb-6">
        {[
          { key: 'overview', label: 'Channel Overview', icon: BarChart3 },
          { key: 'optimization', label: 'Optimization', icon: Settings },
          { key: 'audiences', label: 'Audiences', icon: Users },
          { key: 'remarketing', label: 'Remarketing', icon: RefreshCw }
        ].map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setViewMode(key as any)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg border transition ${
              viewMode === key 
                ? 'bg-blue-600 text-white border-blue-600' 
                : 'bg-white text-gray-700 border-gray-300 hover:border-gray-400'
            }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </div>

      {/* Channel Overview */}
      {viewMode === 'overview' && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Radio className="w-5 h-5 text-blue-600" />
                Marketing Channel Performance
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {marketingChannels.map((channel) => (
                  <div key={channel.id} className="p-4 border rounded-lg hover:shadow-md transition-all">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                          {getChannelIcon(channel.type)}
                        </div>
                        <div>
                          <h4 className="font-semibold">{channel.name}</h4>
                          <p className="text-xs text-gray-500 capitalize">{channel.type}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        {getStatusIcon(channel.status)}
                        <Badge variant={channel.status === 'active' ? 'default' : 'secondary'}>
                          {channel.status}
                        </Badge>
                      </div>
                    </div>

                    <div className="space-y-3">
                      <div className="flex justify-between items-center">
                        <span className="text-sm text-gray-600">Budget Usage</span>
                        <span className="text-sm font-medium">
                          ${(channel.actualSpend / 1000).toFixed(1)}K / ${(channel.monthlyBudget / 1000).toFixed(1)}K
                        </span>
                      </div>
                      <Progress value={(channel.actualSpend / channel.monthlyBudget) * 100} className="h-2" />
                      
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <div className="text-gray-600">ROI</div>
                          <div className="font-semibold text-green-600">{channel.roi}%</div>
                        </div>
                        <div>
                          <div className="text-gray-600">Leads</div>
                          <div className="font-semibold">{channel.leads}</div>
                        </div>
                        <div>
                          <div className="text-gray-600">Clients</div>
                          <div className="font-semibold">{channel.clients}</div>
                        </div>
                        <div>
                          <div className="text-gray-600">CPA</div>
                          <div className="font-semibold">${channel.cpa}</div>
                        </div>
                      </div>

                      <div className="pt-3 border-t">
                        <div className="text-xs text-gray-600 mb-1">Next Action:</div>
                        <div className="text-xs font-medium">{channel.nextAction}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Cross-Channel Campaigns */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Zap className="w-5 h-5 text-purple-600" />
                Cross-Channel Campaign Orchestration
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {crossChannelCampaigns.map((campaign) => (
                  <div key={campaign.id} className="p-4 border rounded-lg">
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <h4 className="font-semibold">{campaign.name}</h4>
                        <p className="text-sm text-gray-600 mt-1">{campaign.objective}</p>
                        <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                          <span>{campaign.startDate} - {campaign.endDate}</span>
                          <span>Target: {campaign.primaryAudience}</span>
                        </div>
                      </div>
                      <div className="text-right">
                        <Badge className={getPerformanceColor(campaign.performance)} variant="secondary">
                          {campaign.performance} targets
                        </Badge>
                        <div className="text-sm font-medium mt-1">
                          ${(campaign.actualSpend / 1000).toFixed(0)}K / ${(campaign.totalBudget / 1000).toFixed(0)}K
                        </div>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                      <div>
                        <div className="text-xs text-gray-600">Reach</div>
                        <div className="font-semibold">{(campaign.kpis.reach / 1000).toFixed(0)}K</div>
                      </div>
                      <div>
                        <div className="text-xs text-gray-600">Frequency</div>
                        <div className="font-semibold">{campaign.kpis.frequency}x</div>
                      </div>
                      <div>
                        <div className="text-xs text-gray-600">Leads</div>
                        <div className="font-semibold">{campaign.kpis.leads}</div>
                      </div>
                      <div>
                        <div className="text-xs text-gray-600">Clients</div>
                        <div className="font-semibold">{campaign.kpis.clients}</div>
                      </div>
                    </div>

                    <div className="flex items-center justify-between">
                      <div className="flex gap-2">
                        {campaign.channels.map((channel, index) => (
                          <Badge key={index} variant="outline" className="text-xs">
                            {channel}
                          </Badge>
                        ))}
                      </div>
                      <button className="px-3 py-1 bg-blue-600 text-white text-xs rounded hover:bg-blue-700 transition">
                        View Details
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Audience Segmentation */}
      {viewMode === 'audiences' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="w-5 h-5 text-green-600" />
              Advanced Audience Management
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-6">
              {audienceSegments.map((segment) => (
                <div key={segment.id} className="p-4 border rounded-lg">
                  <div className="flex items-start justify-between mb-4">
                    <div>
                      <h4 className="font-semibold">{segment.name}</h4>
                      <p className="text-sm text-gray-600">
                        {segment.size.toLocaleString()} people • {segment.demographics.ageRange} • {segment.demographics.income}
                      </p>
                    </div>
                    <div className="text-right">
                      <div className="text-lg font-bold text-green-600">
                        ${segment.lifetimeValue.toLocaleString()}
                      </div>
                      <div className="text-xs text-gray-500">Lifetime Value</div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                    <div>
                      <div className="text-sm font-medium mb-2">Demographics</div>
                      <div className="text-xs space-y-1">
                        <div>Age: {segment.demographics.ageRange}</div>
                        <div>Income: {segment.demographics.income}</div>
                        <div>Education: {segment.demographics.education}</div>
                        <div>Location: {segment.demographics.location}</div>
                      </div>
                    </div>
                    
                    <div>
                      <div className="text-sm font-medium mb-2">Media Consumption</div>
                      <div className="text-xs space-y-1">
                        <div>Channels: {segment.mediaConsumption.primaryChannels.join(', ')}</div>
                        <div>Peak Hours: {segment.mediaConsumption.peakHours}</div>
                        <div>Devices: {segment.mediaConsumption.deviceUsage.join(', ')}</div>
                      </div>
                    </div>
                    
                    <div>
                      <div className="text-sm font-medium mb-2">Performance</div>
                      <div className="text-xs space-y-1">
                        <div>Conversion Rate: {segment.conversionRate}%</div>
                        <div>Acquisition Cost: ${segment.acquisitionCost}</div>
                        <div>LTV/CAC Ratio: {(segment.lifetimeValue / segment.acquisitionCost).toFixed(1)}x</div>
                      </div>
                    </div>
                  </div>

                  <div className="pt-3 border-t">
                    <div className="text-sm font-medium mb-2">Preferred Messaging</div>
                    <div className="flex gap-2">
                      {segment.preferredMessaging.map((message, index) => (
                        <Badge key={index} variant="outline" className="text-xs">
                          {message}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Remarketing Flows */}
      {viewMode === 'remarketing' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <RefreshCw className="w-5 h-5 text-orange-600" />
              Advanced Remarketing & Audience Management
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-6">
              {remarketingFlows.map((flow) => (
                <div key={flow.id} className="p-4 border rounded-lg">
                  <div className="flex items-start justify-between mb-4">
                    <div>
                      <h4 className="font-semibold">{flow.name}</h4>
                      <p className="text-sm text-gray-600">Trigger: {flow.triggerEvent}</p>
                    </div>
                    <div className="text-right">
                      <div className="text-lg font-bold text-green-600">{flow.roi}% ROI</div>
                      <div className="text-xs text-gray-500">
                        {flow.activeContacts} active • {flow.totalConversions} total conversions
                      </div>
                    </div>
                  </div>

                  <div className="space-y-3">
                    {flow.sequence.map((step, index) => (
                      <div key={step.step} className="flex items-center gap-4 p-3 bg-gray-50 rounded-lg">
                        <div className="w-8 h-8 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-medium">
                          {step.step}
                        </div>
                        
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <Badge variant="outline" className="text-xs">
                              {step.channel}
                            </Badge>
                            <span className="text-xs text-gray-500">{step.timing}</span>
                          </div>
                          <div className="text-sm font-medium">{step.message}</div>
                        </div>
                        
                        <div className="text-right">
                          <div className="text-sm font-bold text-green-600">
                            {step.conversionRate}%
                          </div>
                          <div className="text-xs text-gray-500">conversion</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}