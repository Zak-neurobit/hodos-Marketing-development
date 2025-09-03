'use client'

/**
 * Enterprise Sales Dashboard for HODOS Platform
 * 
 * Comprehensive dashboard for managing enterprise sales operations:
 * - Lead qualification and pipeline management
 * - Customer onboarding progress tracking  
 * - Account health monitoring and renewal prediction
 * - Revenue optimization and forecasting analytics
 * - Real-time performance metrics and insights
 * 
 * Designed for Phase 2 (25 law firms) to Phase 3 (100+ law firms) scaling.
 */

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, PieChart, Pie, Cell, AreaChart, Area
} from 'recharts'
import {
  TrendingUp, TrendingDown, Users, DollarSign, Target, AlertTriangle,
  CheckCircle, Clock, Star, ArrowUpRight, ArrowDownRight, Filter,
  Download, RefreshCw, Plus, Search, Calendar, Bell
} from 'lucide-react'

// Types
interface LeadQualification {
  id: string
  company_name: string
  contact_name: string
  lead_score: number
  qualification_status: string
  recommended_tier: string
  estimated_deal_size: number
  close_probability: number
  created_at: string
  next_actions: string[]
  red_flags: string[]
}

interface SalesOpportunity {
  id: string
  opportunity_name: string
  company_name: string
  sales_stage: string
  deal_size: number
  close_probability: number
  expected_close_date: string
  assigned_sales_rep: string
  last_activity: string
}

interface AccountHealth {
  account_id: string
  account_name: string
  health_score: number
  health_status: string
  usage_score: number
  satisfaction_score: number
  engagement_score: number
  trend_direction: string
  days_to_renewal: number
  risk_factors: string[]
}

interface DashboardMetrics {
  total_pipeline_value: number
  weighted_pipeline: number
  win_rate: number
  average_deal_size: number
  sales_cycle_length: number
  forecast_accuracy: number
  current_arr: number
  optimization_potential: number
}

export default function EnterpriseSalesDashboard() {
  // State management
  const [dashboardData, setDashboardData] = useState<any>(null)
  const [leads, setLeads] = useState<LeadQualification[]>([])
  const [opportunities, setOpportunities] = useState<SalesOpportunity[]>([])
  const [accounts, setAccounts] = useState<AccountHealth[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedTimeRange, setSelectedTimeRange] = useState('current_quarter')
  const [selectedSalesRep, setSelectedSalesRep] = useState('all')
  const [activeTab, setActiveTab] = useState('overview')

  // Sample data for demonstration
  const sampleMetrics: DashboardMetrics = {
    total_pipeline_value: 2450000,
    weighted_pipeline: 1225000,
    win_rate: 32.5,
    average_deal_size: 85000,
    sales_cycle_length: 120,
    forecast_accuracy: 87.2,
    current_arr: 3250000,
    optimization_potential: 425000
  }

  const samplePipelineData = [
    { stage: 'Prospecting', count: 45, value: 850000 },
    { stage: 'Discovery', count: 32, value: 720000 },
    { stage: 'Qualification', count: 28, value: 680000 },
    { stage: 'Demo', count: 22, value: 590000 },
    { stage: 'Proposal', count: 15, value: 485000 },
    { stage: 'Negotiation', count: 8, value: 320000 },
    { stage: 'Closing', count: 5, value: 225000 }
  ]

  const sampleRevenueData = [
    { month: 'Jan', pipeline: 1200000, closed: 280000, forecast: 320000 },
    { month: 'Feb', pipeline: 1350000, closed: 315000, forecast: 365000 },
    { month: 'Mar', pipeline: 1480000, closed: 392000, forecast: 398000 },
    { month: 'Apr', pipeline: 1625000, closed: 445000, forecast: 425000 },
    { month: 'May', pipeline: 1750000, closed: 478000, forecast: 485000 },
    { month: 'Jun', pipeline: 1890000, closed: 512000, forecast: 525000 }
  ]

  const sampleAccountHealth = [
    { name: 'Excellent (90-100)', value: 12, color: '#10B981' },
    { name: 'Good (70-89)', value: 28, color: '#3B82F6' },
    { name: 'Fair (50-69)', value: 18, color: '#F59E0B' },
    { name: 'Poor (30-49)', value: 8, color: '#EF4444' },
    { name: 'Critical (0-29)', value: 3, color: '#DC2626' }
  ]

  // Load dashboard data
  useEffect(() => {
    const loadDashboardData = async () => {
      setLoading(true)
      try {
        // In production, this would make actual API calls
        // const response = await fetch('/api/v1/enterprise-sales/analytics/dashboard')
        // const data = await response.json()
        
        // Using sample data for now
        setTimeout(() => {
          setDashboardData(sampleMetrics)
          setLoading(false)
        }, 1000)
      } catch (error) {
        console.error('Failed to load dashboard data:', error)
        setLoading(false)
      }
    }

    loadDashboardData()
  }, [selectedTimeRange, selectedSalesRep])

  // Utility functions
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(amount)
  }

  const formatPercentage = (value: number) => {
    return `${value.toFixed(1)}%`
  }

  const getHealthStatusColor = (score: number) => {
    if (score >= 90) return 'text-green-600 bg-green-100'
    if (score >= 70) return 'text-blue-600 bg-blue-100'
    if (score >= 50) return 'text-yellow-600 bg-yellow-100'
    if (score >= 30) return 'text-orange-600 bg-orange-100'
    return 'text-red-600 bg-red-100'
  }

  const getStageColor = (stage: string) => {
    const colors = {
      'Prospecting': 'bg-gray-100 text-gray-800',
      'Discovery': 'bg-blue-100 text-blue-800',
      'Qualification': 'bg-indigo-100 text-indigo-800',
      'Demo': 'bg-purple-100 text-purple-800',
      'Proposal': 'bg-yellow-100 text-yellow-800',
      'Negotiation': 'bg-orange-100 text-orange-800',
      'Closing': 'bg-green-100 text-green-800'
    }
    return colors[stage as keyof typeof colors] || 'bg-gray-100 text-gray-800'
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <RefreshCw className="h-8 w-8 animate-spin text-blue-600" />
          <p className="text-gray-600">Loading enterprise sales dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      {/* Header */}
      <div className="mb-8">
        <div className="flex justify-between items-start">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              Enterprise Sales Dashboard
            </h1>
            <p className="text-gray-600">
              Comprehensive B2B sales management for law firm acquisition
            </p>
          </div>
          
          <div className="flex space-x-3">
            <Select value={selectedTimeRange} onValueChange={setSelectedTimeRange}>
              <SelectTrigger className="w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="current_quarter">Current Quarter</SelectItem>
                <SelectItem value="last_quarter">Last Quarter</SelectItem>
                <SelectItem value="current_year">Current Year</SelectItem>
                <SelectItem value="last_year">Last Year</SelectItem>
              </SelectContent>
            </Select>
            
            <Select value={selectedSalesRep} onValueChange={setSelectedSalesRep}>
              <SelectTrigger className="w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Sales Reps</SelectItem>
                <SelectItem value="john_doe">John Doe</SelectItem>
                <SelectItem value="jane_smith">Jane Smith</SelectItem>
                <SelectItem value="mike_johnson">Mike Johnson</SelectItem>
              </SelectContent>
            </Select>
            
            <Button variant="outline" size="sm">
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
            
            <Button size="sm">
              <Plus className="h-4 w-4 mr-2" />
              New Lead
            </Button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mt-6 border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            {[
              { id: 'overview', name: 'Overview' },
              { id: 'pipeline', name: 'Sales Pipeline' },
              { id: 'accounts', name: 'Account Management' },
              { id: 'onboarding', name: 'Customer Onboarding' },
              { id: 'analytics', name: 'Revenue Analytics' }
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab.name}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* Key Metrics Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-600 mb-1">Total Pipeline</p>
                    <p className="text-2xl font-bold">
                      {formatCurrency(sampleMetrics.total_pipeline_value)}
                    </p>
                    <p className="text-sm text-green-600 flex items-center mt-1">
                      <TrendingUp className="h-4 w-4 mr-1" />
                      +12.5% vs last quarter
                    </p>
                  </div>
                  <div className="p-3 bg-blue-100 rounded-full">
                    <DollarSign className="h-6 w-6 text-blue-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-600 mb-1">Win Rate</p>
                    <p className="text-2xl font-bold">
                      {formatPercentage(sampleMetrics.win_rate)}
                    </p>
                    <p className="text-sm text-green-600 flex items-center mt-1">
                      <TrendingUp className="h-4 w-4 mr-1" />
                      +2.1% vs last quarter
                    </p>
                  </div>
                  <div className="p-3 bg-green-100 rounded-full">
                    <Target className="h-6 w-6 text-green-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-600 mb-1">Avg Deal Size</p>
                    <p className="text-2xl font-bold">
                      {formatCurrency(sampleMetrics.average_deal_size)}
                    </p>
                    <p className="text-sm text-orange-600 flex items-center mt-1">
                      <TrendingDown className="h-4 w-4 mr-1" />
                      -3.2% vs last quarter
                    </p>
                  </div>
                  <div className="p-3 bg-purple-100 rounded-full">
                    <Star className="h-6 w-6 text-purple-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-600 mb-1">Sales Cycle</p>
                    <p className="text-2xl font-bold">
                      {sampleMetrics.sales_cycle_length}d
                    </p>
                    <p className="text-sm text-green-600 flex items-center mt-1">
                      <TrendingUp className="h-4 w-4 mr-1" />
                      -8 days vs last quarter
                    </p>
                  </div>
                  <div className="p-3 bg-orange-100 rounded-full">
                    <Clock className="h-6 w-6 text-orange-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Pipeline by Stage */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>Sales Pipeline by Stage</span>
                  <Badge variant="outline">
                    {samplePipelineData.reduce((sum, stage) => sum + stage.count, 0)} opportunities
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={samplePipelineData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="stage" />
                    <YAxis yAxisId="left" />
                    <YAxis yAxisId="right" orientation="right" />
                    <Tooltip />
                    <Bar yAxisId="left" dataKey="count" fill="#3B82F6" name="Count" />
                    <Bar yAxisId="right" dataKey="value" fill="#10B981" name="Value ($)" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            {/* Account Health Distribution */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>Account Health Distribution</span>
                  <Badge variant="outline">
                    {sampleAccountHealth.reduce((sum, health) => sum + health.value, 0)} accounts
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={sampleAccountHealth}
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                      label={({ name, value }) => `${name}: ${value}`}
                    >
                      {sampleAccountHealth.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Revenue Trend */}
          <Card>
            <CardHeader>
              <CardTitle>Revenue Trend & Forecast</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={400}>
                <AreaChart data={sampleRevenueData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" />
                  <YAxis />
                  <Tooltip formatter={(value) => formatCurrency(Number(value))} />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="pipeline"
                    stackId="1"
                    stroke="#3B82F6"
                    fill="#3B82F6"
                    fillOpacity={0.3}
                    name="Pipeline"
                  />
                  <Area
                    type="monotone"
                    dataKey="closed"
                    stackId="2"
                    stroke="#10B981"
                    fill="#10B981"
                    fillOpacity={0.6}
                    name="Closed Won"
                  />
                  <Line
                    type="monotone"
                    dataKey="forecast"
                    stroke="#F59E0B"
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    name="Forecast"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Other tabs would be implemented similarly with their specific content */}
      {activeTab !== 'overview' && (
        <Card>
          <CardContent className="p-6">
            <div className="text-center py-12">
              <div className="text-gray-400 mb-4">
                <Users className="h-16 w-16 mx-auto" />
              </div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                {activeTab.charAt(0).toUpperCase() + activeTab.slice(1)} Dashboard
              </h3>
              <p className="text-gray-600">
                This section is under development. Full implementation coming soon.
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}