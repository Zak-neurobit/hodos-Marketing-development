'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { 
  Zap, 
  BarChart3, 
 
  TrendingUp, 
  DollarSign,
  Eye,
  MousePointer,
  Target,
  Plus,
  Settings,
  LogOut,
  ChevronRight
} from 'lucide-react'
import type { User } from '@/types'

interface Campaign {
  id: string
  name: string
  platform: string
  status: string
  budget: number
  spend: number
  impressions: number
  clicks: number
  conversions: number
}

export default function DashboardPage() {
  const router = useRouter()
  const [user, setUser] = useState<User | null>(null)
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Check authentication
    const token = localStorage.getItem('access_token')
    if (!token) {
      router.push('/login')
      return
    }

    // Load data
    const loadDashboardData = async () => {
      try {
        // Fetch user data
        await fetchUserData()
        // Generate mock campaigns for demo
        generateMockCampaigns()
      } finally {
        setLoading(false)
      }
    }
    
    loadDashboardData()
  }, [router])

  const fetchUserData = async () => {
    try {
      const token = localStorage.getItem('access_token')
      const response = await fetch('http://localhost:8000/api/v1/auth/me', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (response.ok) {
        const data = await response.json()
        setUser(data)
      }
    } catch (error) {
      console.error('Failed to fetch user data:', error)
    }
  }

  const generateMockCampaigns = () => {
    // Generate mock data for demo
    const mockCampaigns: Campaign[] = [
      {
        id: '1',
        name: 'Summer Sale 2024',
        platform: 'Facebook',
        status: 'Active',
        budget: 5000,
        spend: 3247.89,
        impressions: 125840,
        clicks: 3892,
        conversions: 248
      },
      {
        id: '2',
        name: 'Brand Awareness Campaign',
        platform: 'Google',
        status: 'Active',
        budget: 3000,
        spend: 1876.34,
        impressions: 89234,
        clicks: 2134,
        conversions: 127
      },
      {
        id: '3',
        name: 'Holiday Product Launch',
        platform: 'TikTok',
        status: 'Paused',
        budget: 10000,
        spend: 4521.78,
        impressions: 234567,
        clicks: 5678,
        conversions: 432
      },
      {
        id: '4',
        name: 'Lead Generation Q4',
        platform: 'LinkedIn',
        status: 'Active',
        budget: 7500,
        spend: 2987.45,
        impressions: 45678,
        clicks: 1234,
        conversions: 89
      }
    ]
    setCampaigns(mockCampaigns)
  }

  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    router.push('/login')
  }

  const stats = [
    {
      label: 'Total Spend',
      value: '$12,633.46',
      change: '+12.5%',
      icon: <DollarSign className="w-5 h-5" />
    },
    {
      label: 'Impressions',
      value: '495.3K',
      change: '+23.1%',
      icon: <Eye className="w-5 h-5" />
    },
    {
      label: 'Clicks',
      value: '12.9K',
      change: '+18.7%',
      icon: <MousePointer className="w-5 h-5" />
    },
    {
      label: 'Conversions',
      value: '896',
      change: '+31.2%',
      icon: <Target className="w-5 h-5" />
    }
  ]

  const platformIcons: Record<string, string> = {
    'Facebook': '📘',
    'Google': '🔍',
    'LinkedIn': '💼',
    'TikTok': '🎵'
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <Link href="/" className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                  <Zap className="w-5 h-5 text-white" />
                </div>
                <span className="text-xl font-bold">HODOS</span>
              </Link>
              
              <nav className="ml-10 flex items-center space-x-8">
                <Link href="/dashboard" className="text-gray-900 font-medium">Dashboard</Link>
                <Link href="/campaigns" className="text-gray-600 hover:text-gray-900">Campaigns</Link>
                <Link href="/analytics" className="text-gray-600 hover:text-gray-900">Analytics</Link>
                <Link href="/ai-tools" className="text-gray-600 hover:text-gray-900">AI Tools</Link>
              </nav>
            </div>
            
            <div className="flex items-center space-x-4">
              <button 
                className="text-gray-600 hover:text-gray-900"
                aria-label="Settings"
              >
                <Settings className="w-5 h-5" />
              </button>
              <button 
                onClick={handleLogout}
                className="text-gray-600 hover:text-gray-900"
                aria-label="Logout"
              >
                <LogOut className="w-5 h-5" />
              </button>
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                  <span className="text-sm font-medium text-blue-600">
                    {user?.name?.charAt(0) || 'U'}
                  </span>
                </div>
                <span className="text-sm font-medium text-gray-700">
                  {user?.name || 'User'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Welcome Section */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">
            Welcome back, {user?.name?.split(' ')[0] || 'User'}!
          </h1>
          <p className="text-gray-600 mt-1">
            Here&apos;s what&apos;s happening with your campaigns today.
          </p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {stats.map((stat, index) => (
            <div key={index} className="bg-white rounded-lg shadow-sm p-6">
              <div className="flex items-center justify-between mb-4">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                  {stat.icon}
                </div>
                <span className={`text-sm font-medium ${
                  stat.change.startsWith('+') ? 'text-green-600' : 'text-red-600'
                }`}>
                  {stat.change}
                </span>
              </div>
              <div className="text-2xl font-bold text-gray-900">{stat.value}</div>
              <div className="text-sm text-gray-600">{stat.label}</div>
            </div>
          ))}
        </div>

        {/* Campaigns Section */}
        <div className="bg-white rounded-lg shadow-sm">
          <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900">Active Campaigns</h2>
            <Link 
              href="/campaigns/new"
              className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition flex items-center text-sm"
            >
              <Plus className="w-4 h-4 mr-1" />
              New Campaign
            </Link>
          </div>
          
          <div className="overflow-x-auto">
            <table className="min-w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Campaign
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Budget
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Performance
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Action
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {campaigns.map((campaign) => (
                  <tr key={campaign.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <span className="text-2xl mr-3">{platformIcons[campaign.platform]}</span>
                        <div>
                          <div className="text-sm font-medium text-gray-900">{campaign.name}</div>
                          <div className="text-sm text-gray-500">{campaign.platform}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                        campaign.status === 'Active' 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-yellow-100 text-yellow-800'
                      }`}>
                        {campaign.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">${campaign.spend.toLocaleString()}</div>
                      <div className="text-sm text-gray-500">of ${campaign.budget.toLocaleString()}</div>
                      <div className="mt-1 w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-blue-600 h-2 rounded-full" 
                          style={{ width: `${(campaign.spend / campaign.budget) * 100}%` }}
                        />
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">
                        {campaign.conversions} conversions
                      </div>
                      <div className="text-sm text-gray-500">
                        {((campaign.conversions / campaign.clicks) * 100).toFixed(1)}% CVR
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <Link 
                        href={`/campaigns/${campaign.id}`}
                        className="text-blue-600 hover:text-blue-900 flex items-center"
                      >
                        View
                        <ChevronRight className="w-4 h-4 ml-1" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
          <Link 
            href="/ai-tools/content"
            className="bg-white rounded-lg shadow-sm p-6 hover:shadow-md transition cursor-pointer"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
                <Zap className="w-6 h-6 text-purple-600" />
              </div>
              <ChevronRight className="w-5 h-5 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">AI Content Generator</h3>
            <p className="text-sm text-gray-600">Create compelling ad copy and content with AI</p>
          </Link>
          
          <Link 
            href="/analytics"
            className="bg-white rounded-lg shadow-sm p-6 hover:shadow-md transition cursor-pointer"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
                <BarChart3 className="w-6 h-6 text-green-600" />
              </div>
              <ChevronRight className="w-5 h-5 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Analytics Dashboard</h3>
            <p className="text-sm text-gray-600">Deep dive into your campaign performance</p>
          </Link>
          
          <Link 
            href="/campaigns/optimize"
            className="bg-white rounded-lg shadow-sm p-6 hover:shadow-md transition cursor-pointer"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
                <TrendingUp className="w-6 h-6 text-orange-600" />
              </div>
              <ChevronRight className="w-5 h-5 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Campaign Optimizer</h3>
            <p className="text-sm text-gray-600">Get AI-powered optimization suggestions</p>
          </Link>
        </div>
      </main>
    </div>
  )
}