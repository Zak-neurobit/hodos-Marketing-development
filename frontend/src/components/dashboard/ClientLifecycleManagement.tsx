'use client'

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  Users, 
  TrendingUp, 
  Phone, 
  Mail, 
  Calendar, 
  MessageSquare,
  Star,
  Gift,
  FileText,
  Clock,
  CheckCircle,
  AlertTriangle,
  Heart,
  Target,
  Award,
  Briefcase,
  UserCheck,
  UserPlus,
  Activity
} from 'lucide-react'

interface ClientJourneyStage {
  stage: string
  name: string
  description: string
  averageDuration: string
  conversionRate: number
  currentClients: number
  dropOffReasons: string[]
  optimizationOpportunities: string[]
}

interface ClientSegment {
  id: string
  name: string
  clientCount: number
  lifetimeValue: number
  retentionRate: number
  referralRate: number
  satisfactionScore: number
  acquisitionCost: number
  characteristics: string[]
  marketingPreferences: string[]
}

interface RetentionCampaign {
  id: string
  name: string
  targetSegment: string
  channel: 'email' | 'sms' | 'phone' | 'mail' | 'event'
  status: 'active' | 'paused' | 'completed' | 'draft'
  launchDate: string
  participantCount: number
  responseRate: number
  retentionImprovement: number
  description: string
}

interface ExpertWitnessBooking {
  id: string
  expertName: string
  specialty: string
  caseType: string
  bookingDate: string
  status: 'confirmed' | 'pending' | 'completed' | 'cancelled'
  rate: number
  clientName: string
  estimatedHours: number
}

export default function ClientLifecycleManagement() {
  const [selectedSegment, setSelectedSegment] = useState<string>('high_value')

  const clientJourney: ClientJourneyStage[] = [
    {
      stage: 'awareness',
      name: 'Awareness',
      description: 'Potential client becomes aware of legal need',
      averageDuration: '2-14 days',
      conversionRate: 23.4,
      currentClients: 1847,
      dropOffReasons: ['No perceived urgency', 'Cost concerns', 'Competitor choice'],
      optimizationOpportunities: ['Educational content', 'Urgency messaging', 'Free consultations']
    },
    {
      stage: 'consideration',
      name: 'Consideration',
      description: 'Researching and evaluating legal options',
      averageDuration: '3-21 days',
      conversionRate: 34.7,
      currentClients: 432,
      dropOffReasons: ['Price shopping', 'Lack of trust', 'Complexity concerns'],
      optimizationOpportunities: ['Social proof', 'Clear pricing', 'Simplified process']
    },
    {
      stage: 'consultation',
      name: 'Initial Consultation',
      description: 'First meeting with attorney',
      averageDuration: '1-3 days',
      conversionRate: 67.8,
      currentClients: 149,
      dropOffReasons: ['Fee structure', 'Case complexity', 'Timeline concerns'],
      optimizationOpportunities: ['Payment plans', 'Expectation setting', 'Follow-up process']
    },
    {
      stage: 'retention',
      name: 'Case Representation',
      description: 'Active legal representation',
      averageDuration: '6-18 months',
      conversionRate: 94.2,
      currentClients: 101,
      dropOffReasons: ['Communication gaps', 'Expectation misalignment', 'Cost overruns'],
      optimizationOpportunities: ['Regular updates', 'Clear communication', 'Budget transparency']
    },
    {
      stage: 'closure',
      name: 'Case Closure',
      description: 'Case resolution and final documentation',
      averageDuration: '2-4 weeks',
      conversionRate: 89.1,
      currentClients: 95,
      dropOffReasons: ['Dissatisfaction with outcome', 'Poor closing experience'],
      optimizationOpportunities: ['Outcome explanation', 'Future legal planning', 'Referral requests']
    },
    {
      stage: 'advocacy',
      name: 'Client Advocacy',
      description: 'Post-case relationship and referrals',
      averageDuration: 'Ongoing',
      conversionRate: 42.6,
      currentClients: 85,
      dropOffReasons: ['Lack of follow-up', 'No future needs', 'Competitor capture'],
      optimizationOpportunities: ['Regular check-ins', 'Legal planning', 'Referral incentives']
    }
  ]

  const clientSegments: ClientSegment[] = [
    {
      id: 'high_value',
      name: 'High-Value Personal Injury',
      clientCount: 234,
      lifetimeValue: 45000,
      retentionRate: 96.8,
      referralRate: 52.3,
      satisfactionScore: 4.9,
      acquisitionCost: 1250,
      characteristics: ['Case value >$100K', 'Complex injuries', 'Long-term treatment'],
      marketingPreferences: ['Personal attention', 'Phone calls', 'In-person meetings']
    },
    {
      id: 'family_law',
      name: 'Family Law Clients',
      clientCount: 456,
      lifetimeValue: 12500,
      retentionRate: 87.4,
      referralRate: 34.8,
      satisfactionScore: 4.6,
      acquisitionCost: 780,
      characteristics: ['Divorce/custody', 'Emotional needs', 'Ongoing support'],
      marketingPreferences: ['Email updates', 'Text messages', 'Portal access']
    },
    {
      id: 'business_clients',
      name: 'Business Clients',
      clientCount: 178,
      lifetimeValue: 28000,
      retentionRate: 92.1,
      referralRate: 67.4,
      satisfactionScore: 4.7,
      acquisitionCost: 1890,
      characteristics: ['Ongoing legal needs', 'Multiple matters', 'Budget conscious'],
      marketingPreferences: ['Email', 'Professional events', 'Digital communication']
    },
    {
      id: 'first_time',
      name: 'First-Time Legal Clients',
      clientCount: 892,
      lifetimeValue: 8500,
      retentionRate: 73.2,
      referralRate: 28.9,
      satisfactionScore: 4.3,
      acquisitionCost: 420,
      characteristics: ['New to legal services', 'Price sensitive', 'High anxiety'],
      marketingPreferences: ['Educational content', 'Simple communication', 'Reassurance']
    }
  ]

  const retentionCampaigns: RetentionCampaign[] = [
    {
      id: '1',
      name: 'Post-Settlement Check-in Program',
      targetSegment: 'High-Value Personal Injury',
      channel: 'phone',
      status: 'active',
      launchDate: '2024-11-01',
      participantCount: 156,
      responseRate: 78.2,
      retentionImprovement: 23.4,
      description: 'Quarterly wellness and legal planning check-ins for settled PI clients'
    },
    {
      id: '2',
      name: 'Family Law Alumni Network',
      targetSegment: 'Family Law Clients',
      channel: 'email',
      status: 'active',
      launchDate: '2024-10-15',
      participantCount: 289,
      responseRate: 45.6,
      retentionImprovement: 18.7,
      description: 'Monthly newsletter with co-parenting tips and legal updates'
    },
    {
      id: '3',
      name: 'Business Client Advisory Board',
      targetSegment: 'Business Clients',
      channel: 'event',
      status: 'active',
      launchDate: '2024-09-01',
      participantCount: 67,
      responseRate: 89.5,
      retentionImprovement: 34.2,
      description: 'Quarterly business law seminars and networking events'
    },
    {
      id: '4',
      name: 'First-Timer Legal Education Series',
      targetSegment: 'First-Time Legal Clients',
      channel: 'email',
      status: 'draft',
      launchDate: '2025-01-01',
      participantCount: 0,
      responseRate: 0,
      retentionImprovement: 0,
      description: 'Educational email series about legal rights and when to seek help'
    }
  ]

  const expertWitnessBookings: ExpertWitnessBooking[] = [
    {
      id: '1',
      expertName: 'Dr. Sarah Thompson',
      specialty: 'Medical - Orthopedic Surgery',
      caseType: 'Personal Injury - Spinal Injury',
      bookingDate: '2025-01-15',
      status: 'confirmed',
      rate: 450,
      clientName: 'Rodriguez v. Metro Transit',
      estimatedHours: 8
    },
    {
      id: '2',
      expertName: 'Michael Chen, PE',
      specialty: 'Engineering - Accident Reconstruction',
      caseType: 'Personal Injury - Motor Vehicle',
      bookingDate: '2025-01-22',
      status: 'pending',
      rate: 375,
      clientName: 'Johnson v. ABC Trucking',
      estimatedHours: 12
    },
    {
      id: '3',
      expertName: 'Dr. Patricia Williams',
      specialty: 'Psychology - Child Development',
      caseType: 'Family Law - Custody Evaluation',
      bookingDate: '2025-01-08',
      status: 'completed',
      rate: 325,
      clientName: 'Miller Family Custody',
      estimatedHours: 6
    },
    {
      id: '4',
      expertName: 'Robert Davis, CPA',
      specialty: 'Financial - Business Valuation',
      caseType: 'Business Law - Partnership Dispute',
      bookingDate: '2025-01-30',
      status: 'confirmed',
      rate: 280,
      clientName: 'TechStart Partners LLC',
      estimatedHours: 15
    }
  ]

  const getSegmentIcon = (segmentId: string) => {
    switch (segmentId) {
      case 'high_value': return <Award className="w-5 h-5 text-gold-600" />
      case 'family_law': return <Heart className="w-5 h-5 text-pink-600" />
      case 'business_clients': return <Briefcase className="w-5 h-5 text-blue-600" />
      case 'first_time': return <UserPlus className="w-5 h-5 text-green-600" />
      default: return <Users className="w-5 h-5 text-gray-600" />
    }
  }

  const getCampaignChannelIcon = (channel: string) => {
    switch (channel) {
      case 'email': return <Mail className="w-4 h-4" />
      case 'sms': return <MessageSquare className="w-4 h-4" />
      case 'phone': return <Phone className="w-4 h-4" />
      case 'mail': return <FileText className="w-4 h-4" />
      case 'event': return <Calendar className="w-4 h-4" />
      default: return <Activity className="w-4 h-4" />
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'confirmed':
      case 'completed':
      case 'active': return <CheckCircle className="w-4 h-4 text-green-600" />
      case 'pending':
      case 'draft': return <Clock className="w-4 h-4 text-yellow-600" />
      case 'cancelled':
      case 'paused': return <AlertTriangle className="w-4 h-4 text-red-600" />
      default: return <Clock className="w-4 h-4 text-gray-600" />
    }
  }

  const totalClients = clientSegments.reduce((sum, segment) => sum + segment.clientCount, 0)
  const averageLifetimeValue = clientSegments.reduce((sum, segment) => sum + (segment.lifetimeValue * segment.clientCount), 0) / totalClients
  const overallRetentionRate = clientSegments.reduce((sum, segment) => sum + (segment.retentionRate * segment.clientCount), 0) / totalClients
  const overallReferralRate = clientSegments.reduce((sum, segment) => sum + (segment.referralRate * segment.clientCount), 0) / totalClients

  return (
    <div className="space-y-6">
      {/* Key Metrics Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Active Clients</CardTitle>
            <Users className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalClients.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground mt-2">
              +12.3% from last month
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Client Retention Rate</CardTitle>
            <Target className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overallRetentionRate.toFixed(1)}%</div>
            <Progress value={overallRetentionRate} className="mt-2" />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Average Lifetime Value</CardTitle>
            <TrendingUp className="h-4 w-4 text-purple-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${averageLifetimeValue.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground mt-2">
              36x acquisition cost
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Referral Rate</CardTitle>
            <Gift className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overallReferralRate.toFixed(1)}%</div>
            <p className="text-xs text-muted-foreground mt-2">
              Industry leading performance
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Client Journey Visualization */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-blue-600" />
            Client Journey Analytics
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-6">
            {clientJourney.map((stage, index) => (
              <div key={stage.stage} className="relative">
                {index < clientJourney.length - 1 && (
                  <div className="absolute left-6 top-12 w-0.5 h-16 bg-gray-300"></div>
                )}
                
                <div className="flex items-start gap-4">
                  <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0">
                    <span className="text-blue-600 font-semibold">{index + 1}</span>
                  </div>
                  
                  <div className="flex-1 bg-gray-50 rounded-lg p-4">
                    <div className="flex items-center justify-between mb-3">
                      <div>
                        <h4 className="font-semibold">{stage.name}</h4>
                        <p className="text-sm text-gray-600">{stage.description}</p>
                      </div>
                      <div className="text-right">
                        <div className="text-sm font-medium">{stage.currentClients} clients</div>
                        <div className="text-xs text-gray-500">{stage.averageDuration}</div>
                      </div>
                    </div>
                    
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="text-sm">Conversion Rate:</span>
                        <Progress value={stage.conversionRate} className="w-24 h-2" />
                        <span className="text-sm font-medium">{stage.conversionRate}%</span>
                      </div>
                      
                      <div className="flex gap-2">
                        <Badge variant="outline" className="text-xs">
                          {stage.optimizationOpportunities[0]}
                        </Badge>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Client Segmentation */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <UserCheck className="w-5 h-5 text-green-600" />
            Client Segmentation Analysis
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {clientSegments.map((segment) => (
              <div
                key={segment.id}
                className={`p-4 border rounded-lg cursor-pointer transition-all ${
                  selectedSegment === segment.id ? 'border-blue-500 bg-blue-50' : 'hover:shadow-md'
                }`}
                onClick={() => setSelectedSegment(segment.id)}
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    {getSegmentIcon(segment.id)}
                    <div>
                      <h4 className="font-semibold">{segment.name}</h4>
                      <p className="text-sm text-gray-600">{segment.clientCount} clients</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-green-600">
                      ${segment.lifetimeValue.toLocaleString()}
                    </div>
                    <div className="text-xs text-gray-500">Lifetime Value</div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <div className="flex justify-between">
                      <span>Retention:</span>
                      <span className="font-medium">{segment.retentionRate}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Referrals:</span>
                      <span className="font-medium">{segment.referralRate}%</span>
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between">
                      <span>Satisfaction:</span>
                      <span className="font-medium flex items-center gap-1">
                        <Star className="w-3 h-3 text-yellow-500 fill-current" />
                        {segment.satisfactionScore}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span>Acq. Cost:</span>
                      <span className="font-medium">${segment.acquisitionCost}</span>
                    </div>
                  </div>
                </div>

                <div className="mt-3 pt-3 border-t">
                  <div className="text-xs text-gray-600">
                    <span className="font-medium">Preferences: </span>
                    {segment.marketingPreferences.join(', ')}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Post-Settlement Retention Campaigns */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Heart className="w-5 h-5 text-red-600" />
            Post-Settlement Retention Campaigns
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {retentionCampaigns.map((campaign) => (
              <div key={campaign.id} className="p-4 border rounded-lg">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                      {getCampaignChannelIcon(campaign.channel)}
                    </div>
                    <div>
                      <h4 className="font-semibold">{campaign.name}</h4>
                      <p className="text-sm text-gray-600">{campaign.description}</p>
                      <div className="text-xs text-gray-500 mt-1">
                        Target: {campaign.targetSegment}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {getStatusIcon(campaign.status)}
                    <Badge variant={campaign.status === 'active' ? 'default' : 'secondary'}>
                      {campaign.status}
                    </Badge>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <div className="text-gray-600">Participants</div>
                    <div className="font-semibold">{campaign.participantCount}</div>
                  </div>
                  <div>
                    <div className="text-gray-600">Response Rate</div>
                    <div className="font-semibold">{campaign.responseRate}%</div>
                  </div>
                  <div>
                    <div className="text-gray-600">Retention Improvement</div>
                    <div className="font-semibold text-green-600">+{campaign.retentionImprovement}%</div>
                  </div>
                  <div>
                    <div className="text-gray-600">Launch Date</div>
                    <div className="font-semibold">{campaign.launchDate}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Expert Witness Network */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Briefcase className="w-5 h-5 text-purple-600" />
            Expert Witness Network Management
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {expertWitnessBookings.map((booking) => (
              <div key={booking.id} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
                    <Award className="w-6 h-6 text-purple-600" />
                  </div>
                  <div>
                    <h4 className="font-semibold">{booking.expertName}</h4>
                    <div className="text-sm text-gray-600">{booking.specialty}</div>
                    <div className="text-xs text-gray-500">{booking.caseType}</div>
                  </div>
                </div>

                <div className="text-center">
                  <div className="text-sm text-gray-600">Client</div>
                  <div className="font-medium">{booking.clientName}</div>
                </div>

                <div className="text-center">
                  <div className="text-sm text-gray-600">Date</div>
                  <div className="font-medium">{booking.bookingDate}</div>
                </div>

                <div className="text-center">
                  <div className="text-sm text-gray-600">Rate</div>
                  <div className="font-medium">${booking.rate}/hr</div>
                  <div className="text-xs text-gray-500">{booking.estimatedHours}h est.</div>
                </div>

                <div className="flex items-center gap-2">
                  {getStatusIcon(booking.status)}
                  <Badge variant={booking.status === 'confirmed' ? 'default' : 'secondary'}>
                    {booking.status}
                  </Badge>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 p-4 bg-blue-50 rounded-lg">
            <h4 className="font-semibold text-blue-900 mb-2">Expert Witness Network Stats</h4>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-sm">
              <div>
                <div className="text-blue-700">Active Experts</div>
                <div className="text-xl font-bold text-blue-900">47</div>
              </div>
              <div>
                <div className="text-blue-700">This Month Bookings</div>
                <div className="text-xl font-bold text-blue-900">12</div>
              </div>
              <div>
                <div className="text-blue-700">Average Rate</div>
                <div className="text-xl font-bold text-blue-900">$358/hr</div>
              </div>
              <div>
                <div className="text-blue-700">Booking Success Rate</div>
                <div className="text-xl font-bold text-blue-900">94.2%</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}