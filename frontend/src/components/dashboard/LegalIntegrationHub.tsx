'use client'

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  Network, 
  CheckCircle, 
  RefreshCw, 
  AlertTriangle, 
  Building, 
  BarChart3,
  Settings,
  Clock,
  Database,
  Zap,
  Workflow,
  Shield,
  Download,
  Upload,
  Activity
} from 'lucide-react'

interface IntegrationPlatform {
  id: string
  name: string
  category: 'practice_management' | 'billing' | 'document' | 'communication' | 'analytics'
  status: 'connected' | 'syncing' | 'error' | 'disconnected' | 'pending'
  lastSync: string
  recordCount: number
  health: 'excellent' | 'good' | 'warning' | 'critical'
  syncSpeed: number // records per minute
  apiVersion: string
  dataTypes: string[]
  monthlyApiCalls: number
  apiLimit: number
}

interface DataFlow {
  source: string
  destination: string
  recordType: string
  volume: number
  frequency: string
  status: 'active' | 'paused' | 'error'
  lastTransfer: string
}

interface SyncActivity {
  id: string
  platform: string
  action: 'sync' | 'update' | 'create' | 'delete'
  recordType: string
  recordCount: number
  timestamp: string
  status: 'completed' | 'failed' | 'in_progress'
  duration: number
}

export default function LegalIntegrationHub() {
  const [selectedPlatform, setSelectedPlatform] = useState<string | null>(null)

  const integrationPlatforms: IntegrationPlatform[] = [
    {
      id: 'clio',
      name: 'Clio',
      category: 'practice_management',
      status: 'connected',
      lastSync: '2 minutes ago',
      recordCount: 15420,
      health: 'excellent',
      syncSpeed: 340,
      apiVersion: 'v4',
      dataTypes: ['Cases', 'Contacts', 'Time Entries', 'Documents', 'Calendar'],
      monthlyApiCalls: 47320,
      apiLimit: 100000
    },
    {
      id: 'mycase',
      name: 'MyCase',
      category: 'practice_management',
      status: 'syncing',
      lastSync: 'Now',
      recordCount: 8934,
      health: 'good',
      syncSpeed: 250,
      apiVersion: 'v2',
      dataTypes: ['Cases', 'Clients', 'Tasks', 'Messages'],
      monthlyApiCalls: 32150,
      apiLimit: 75000
    },
    {
      id: 'practicepanther',
      name: 'PracticePanther',
      category: 'practice_management',
      status: 'connected',
      lastSync: '5 minutes ago',
      recordCount: 12567,
      health: 'excellent',
      syncSpeed: 420,
      apiVersion: 'v1.2',
      dataTypes: ['Matters', 'Contacts', 'Time', 'Billing', 'Documents'],
      monthlyApiCalls: 28670,
      apiLimit: 60000
    },
    {
      id: 'timesolv',
      name: 'TimeSolv',
      category: 'billing',
      status: 'error',
      lastSync: '2 hours ago',
      recordCount: 3421,
      health: 'critical',
      syncSpeed: 0,
      apiVersion: 'v3.1',
      dataTypes: ['Time Entries', 'Invoices', 'Expenses'],
      monthlyApiCalls: 0,
      apiLimit: 50000
    },
    {
      id: 'lawpay',
      name: 'LawPay',
      category: 'billing',
      status: 'connected',
      lastSync: '1 minute ago',
      recordCount: 9876,
      health: 'good',
      syncSpeed: 180,
      apiVersion: 'v2.0',
      dataTypes: ['Payments', 'Trust Transactions', 'Fee Transactions'],
      monthlyApiCalls: 15430,
      apiLimit: 40000
    },
    {
      id: 'smokeball',
      name: 'SmokeBall',
      category: 'document',
      status: 'connected',
      lastSync: '3 minutes ago',
      recordCount: 7654,
      health: 'excellent',
      syncSpeed: 290,
      apiVersion: 'v1.5',
      dataTypes: ['Documents', 'Matters', 'Contacts', 'Forms'],
      monthlyApiCalls: 22340,
      apiLimit: 80000
    }
  ]

  const dataFlows: DataFlow[] = [
    {
      source: 'Clio',
      destination: 'HODOS Analytics',
      recordType: 'Case Data',
      volume: 1247,
      frequency: 'Real-time',
      status: 'active',
      lastTransfer: '30 seconds ago'
    },
    {
      source: 'MyCase',
      destination: 'HODOS Analytics',
      recordType: 'Client Communications',
      volume: 892,
      frequency: 'Every 5 minutes',
      status: 'active',
      lastTransfer: '2 minutes ago'
    },
    {
      source: 'LawPay',
      destination: 'HODOS Financial',
      recordType: 'Payment Data',
      volume: 156,
      frequency: 'Every 15 minutes',
      status: 'active',
      lastTransfer: '8 minutes ago'
    },
    {
      source: 'TimeSolv',
      destination: 'HODOS Billing',
      recordType: 'Time Entries',
      volume: 0,
      frequency: 'Hourly',
      status: 'error',
      lastTransfer: '2 hours ago'
    }
  ]

  const recentSyncActivity: SyncActivity[] = [
    {
      id: '1',
      platform: 'Clio',
      action: 'sync',
      recordType: 'New Cases',
      recordCount: 23,
      timestamp: '2 minutes ago',
      status: 'completed',
      duration: 45
    },
    {
      id: '2',
      platform: 'MyCase',
      action: 'update',
      recordType: 'Contact Updates',
      recordCount: 156,
      timestamp: '5 minutes ago',
      status: 'completed',
      duration: 120
    },
    {
      id: '3',
      platform: 'PracticePanther',
      action: 'sync',
      recordType: 'Time Entries',
      recordCount: 87,
      timestamp: '8 minutes ago',
      status: 'completed',
      duration: 78
    },
    {
      id: '4',
      platform: 'TimeSolv',
      action: 'sync',
      recordType: 'Billing Data',
      recordCount: 0,
      timestamp: '2 hours ago',
      status: 'failed',
      duration: 0
    }
  ]

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'connected': return <CheckCircle className="w-4 h-4 text-green-600" />
      case 'syncing': return <RefreshCw className="w-4 h-4 text-blue-600 animate-spin" />
      case 'error': return <AlertTriangle className="w-4 h-4 text-red-600" />
      case 'disconnected': return <AlertTriangle className="w-4 h-4 text-gray-400" />
      case 'pending': return <Clock className="w-4 h-4 text-yellow-600" />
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

  const getCategoryIcon = (category: string) => {
    switch (category) {
      case 'practice_management': return <Building className="w-5 h-5" />
      case 'billing': return <BarChart3 className="w-5 h-5" />
      case 'document': return <Database className="w-5 h-5" />
      case 'communication': return <Network className="w-5 h-5" />
      case 'analytics': return <Activity className="w-5 h-5" />
      default: return <Settings className="w-5 h-5" />
    }
  }

  const getFlowStatusIcon = (status: string) => {
    switch (status) {
      case 'active': return <CheckCircle className="w-4 h-4 text-green-600" />
      case 'paused': return <Clock className="w-4 h-4 text-yellow-600" />
      case 'error': return <AlertTriangle className="w-4 h-4 text-red-600" />
      default: return <Clock className="w-4 h-4 text-gray-400" />
    }
  }

  const totalRecords = integrationPlatforms.reduce((sum, platform) => sum + platform.recordCount, 0)
  const connectedPlatforms = integrationPlatforms.filter(p => p.status === 'connected').length
  const totalApiCalls = integrationPlatforms.reduce((sum, platform) => sum + platform.monthlyApiCalls, 0)

  return (
    <div className="space-y-6">
      {/* Integration Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Connected Platforms</CardTitle>
            <Network className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{connectedPlatforms}/{integrationPlatforms.length}</div>
            <Progress value={(connectedPlatforms / integrationPlatforms.length) * 100} className="mt-2" />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Records Synced</CardTitle>
            <Database className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalRecords.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground mt-2">
              Across all platforms
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Monthly API Usage</CardTitle>
            <Zap className="h-4 w-4 text-purple-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalApiCalls.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground mt-2">
              API calls this month
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">System Health</CardTitle>
            <Shield className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">95.3%</div>
            <p className="text-xs text-muted-foreground mt-2">
              Overall uptime
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Platform Status Grid */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Building className="w-5 h-5 text-blue-600" />
            Legal Software Platforms
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {integrationPlatforms.map((platform) => (
              <div
                key={platform.id}
                className="p-4 border rounded-lg hover:shadow-md transition-all cursor-pointer"
                onClick={() => setSelectedPlatform(platform.id)}
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                      {getCategoryIcon(platform.category)}
                    </div>
                    <div>
                      <h4 className="font-semibold">{platform.name}</h4>
                      <p className="text-xs text-gray-500 capitalize">{platform.category.replace('_', ' ')}</p>
                    </div>
                  </div>
                  {getStatusIcon(platform.status)}
                </div>

                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Health</span>
                    <Badge className={getHealthColor(platform.health)} variant="secondary">
                      {platform.health}
                    </Badge>
                  </div>
                  
                  <div className="flex justify-between text-sm">
                    <span>Records</span>
                    <span className="font-medium">{platform.recordCount.toLocaleString()}</span>
                  </div>

                  <div className="flex justify-between text-sm">
                    <span>Last Sync</span>
                    <span className="font-medium">{platform.lastSync}</span>
                  </div>

                  <div className="flex justify-between text-sm">
                    <span>API Usage</span>
                    <span className="font-medium">
                      {Math.round((platform.monthlyApiCalls / platform.apiLimit) * 100)}%
                    </span>
                  </div>
                  <Progress 
                    value={(platform.monthlyApiCalls / platform.apiLimit) * 100} 
                    className="h-1"
                  />
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Data Flow Visualization */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Workflow className="w-5 h-5 text-green-600" />
            Real-Time Data Flow
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {dataFlows.map((flow, index) => (
              <div key={index} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 bg-blue-600 rounded-full"></div>
                    <span className="font-medium">{flow.source}</span>
                  </div>
                  
                  <div className="flex items-center gap-2">
                    {flow.status === 'active' ? (
                      <div className="flex gap-1">
                        <div className="w-2 h-2 bg-blue-600 rounded-full animate-pulse"></div>
                        <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse delay-100"></div>
                        <div className="w-2 h-2 bg-blue-200 rounded-full animate-pulse delay-200"></div>
                      </div>
                    ) : (
                      <div className="w-6 h-0.5 bg-red-300"></div>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 bg-green-600 rounded-full"></div>
                    <span className="font-medium">{flow.destination}</span>
                  </div>
                </div>

                <div className="text-right">
                  <div className="flex items-center gap-3">
                    <div>
                      <div className="text-sm font-medium">{flow.recordType}</div>
                      <div className="text-xs text-gray-500">{flow.volume} records</div>
                    </div>
                    <div>
                      <div className="text-sm font-medium">{flow.frequency}</div>
                      <div className="text-xs text-gray-500">{flow.lastTransfer}</div>
                    </div>
                    {getFlowStatusIcon(flow.status)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Recent Sync Activity */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-purple-600" />
            Recent Sync Activity
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {recentSyncActivity.map((activity) => (
              <div key={activity.id} className="flex items-center justify-between p-3 border rounded-lg">
                <div className="flex items-center gap-3">
                  <div className={`w-2 h-2 rounded-full ${
                    activity.status === 'completed' ? 'bg-green-600' :
                    activity.status === 'failed' ? 'bg-red-600' : 'bg-yellow-600'
                  }`}></div>
                  
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium">{activity.platform}</span>
                      <Badge variant="outline" className="text-xs">
                        {activity.action}
                      </Badge>
                    </div>
                    <div className="text-sm text-gray-600">
                      {activity.recordType} • {activity.recordCount} records
                    </div>
                  </div>
                </div>

                <div className="text-right">
                  <div className="text-sm font-medium">{activity.timestamp}</div>
                  <div className="text-xs text-gray-500">
                    {activity.duration > 0 ? `${activity.duration}s` : 'Failed'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}