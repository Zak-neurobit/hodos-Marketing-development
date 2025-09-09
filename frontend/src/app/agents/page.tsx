'use client'

import { useState, useEffect } from 'react'
import { 
  Bot, 
  Search,
  Filter,
  Play,
  Pause,
  Settings,
  Activity,
  TrendingUp,
  Zap,
  RefreshCw,
  Plus,
  Eye,
  AlertTriangle,
  CheckCircle,
  Clock,
  BarChart3,
  Target,
  FileText,
  MessageSquare,
  Video,
  Globe,
  Shield,
  Users,
  Brain,
  DollarSign,
  Gavel
} from 'lucide-react'
import { api, type Agent } from '@/lib/api'
import { useToast } from '@/components/ui/toast-provider'
import { LuxuryCard } from '@/components/ui/luxury-card'
import { GoldenButton } from '@/components/ui/golden-button'
import { EmptyStateCard } from '@/components/ui/empty-state'
import { AgentCardSkeleton } from '@/components/ui/loading-skeleton'

const getAgentIcon = (type: string) => {
  switch (type.toLowerCase()) {
    case 'lead generation':
      return <Target className="w-6 h-6" />
    case 'content creation':
      return <FileText className="w-6 h-6" />
    case 'seo':
      return <TrendingUp className="w-6 h-6" />
    case 'analytics':
      return <BarChart3 className="w-6 h-6" />
    case 'social media':
      return <MessageSquare className="w-6 h-6" />
    case 'video':
      return <Video className="w-6 h-6" />
    case 'email':
      return <MessageSquare className="w-6 h-6" />
    case 'legal':
      return <Gavel className="w-6 h-6" />
    case 'predictive':
      return <Brain className="w-6 h-6" />
    default:
      return <Bot className="w-6 h-6" />
  }
}

const getAgentGradient = (type: string) => {
  switch (type.toLowerCase()) {
    case 'lead generation':
      return 'from-blue-500 to-purple-500'
    case 'content creation':
      return 'from-green-500 to-teal-500'
    case 'seo':
      return 'from-yellow-500 to-orange-500'
    case 'analytics':
      return 'from-purple-500 to-pink-500'
    case 'social media':
      return 'from-pink-500 to-rose-500'
    case 'video':
      return 'from-red-500 to-orange-500'
    case 'email':
      return 'from-indigo-500 to-blue-500'
    case 'legal':
      return 'from-emerald-500 to-teal-500'
    case 'predictive':
      return 'from-cyan-500 to-blue-500'
    default:
      return 'from-gray-500 to-gray-600'
  }
}

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [filterType, setFilterType] = useState<string>('all')
  const [filterStatus, setFilterStatus] = useState<string>('all')
  const { success, error } = useToast()

  const loadAgents = async (isRefresh = false) => {
    try {
      if (isRefresh) setRefreshing(true)
      const response = await api.getAgents()
      
      if (response.success && response.data) {
        setAgents(response.data)
        if (isRefresh) {
          success("Agents refreshed", "Latest agent data loaded successfully")
        }
      } else {
        throw new Error(response.error || 'Failed to load agents')
      }
    } catch (err) {
      console.error('Agents load error:', err)
      error("Failed to load agents", err instanceof Error ? err.message : "Please try again")
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => {
    loadAgents()
  }, [])

  const handleAgentAction = async (action: 'start' | 'stop', agent: Agent) => {
    try {
      const response = action === 'start' 
        ? await api.startAgent(agent.id)
        : await api.stopAgent(agent.id)
      
      if (response.success) {
        success(`Agent ${action}ed`, `${agent.name} has been ${action}ed successfully`)
        // Update local state
        setAgents(prev => prev.map(a => 
          a.id === agent.id 
            ? { ...a, status: action === 'start' ? 'running' : 'idle' }
            : a
        ))
      } else {
        throw new Error(response.error || `Failed to ${action} agent`)
      }
    } catch (err) {
      error(`Failed to ${action} agent`, err instanceof Error ? err.message : "Please try again")
    }
  }

  const getStatusColor = (status: Agent['status']) => {
    switch (status) {
      case 'running':
        return 'bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-400 border-green-200 dark:border-green-800'
      case 'idle':
        return 'bg-blue-100 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-800'
      case 'stopped':
        return 'bg-gray-100 dark:bg-gray-900/20 text-gray-700 dark:text-gray-400 border-gray-200 dark:border-gray-800'
      case 'error':
        return 'bg-red-100 dark:bg-red-900/20 text-red-700 dark:text-red-400 border-red-200 dark:border-red-800'
      default:
        return 'bg-gray-100 dark:bg-gray-900/20 text-gray-700 dark:text-gray-400 border-gray-200 dark:border-gray-800'
    }
  }

  const getStatusIcon = (status: Agent['status']) => {
    switch (status) {
      case 'running':
        return <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
      case 'idle':
        return <div className="w-2 h-2 bg-blue-500 rounded-full" />
      case 'stopped':
        return <div className="w-2 h-2 bg-gray-400 rounded-full" />
      case 'error':
        return <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
      default:
        return <div className="w-2 h-2 bg-gray-400 rounded-full" />
    }
  }

  // Filter agents
  const filteredAgents = agents.filter(agent => {
    const matchesSearch = agent.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         agent.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         agent.type.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesType = filterType === 'all' || agent.type.toLowerCase().includes(filterType.toLowerCase())
    const matchesStatus = filterStatus === 'all' || agent.status === filterStatus
    return matchesSearch && matchesType && matchesStatus
  })

  // Get unique types for filter
  const agentTypes = ['all', ...new Set(agents.map(agent => agent.type))]
  const agentStatuses = ['all', 'running', 'idle', 'stopped', 'error']

  // Calculate stats
  const stats = {
    total: agents.length,
    running: agents.filter(a => a.status === 'running').length,
    idle: agents.filter(a => a.status === 'idle').length,
    avgPerformance: agents.length ? Math.round(agents.reduce((sum, a) => sum + a.performanceScore, 0) / agents.length) : 0
  }

  if (loading) {
    return (
      <div className="min-h-screen pt-20 md:pt-0 md:ml-64 p-6">
        <div className="max-w-7xl mx-auto space-y-6">
          <div className="flex justify-between items-center">
            <div className="h-8 w-48 bg-gray-200 dark:bg-gray-700 rounded animate-pulse" />
            <div className="h-10 w-32 bg-gray-200 dark:bg-gray-700 rounded animate-pulse" />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[...Array(6)].map((_, i) => (
              <AgentCardSkeleton key={i} />
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen pt-20 md:pt-0 md:ml-64 p-6">
      <div className="max-w-7xl mx-auto space-y-6">
        
        {/* Header */}
        <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100">
              AI Agents Control Center
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Monitor and manage your 65 AI marketing agents
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <button
              onClick={() => loadAgents(true)}
              disabled={refreshing}
              className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </button>
            
            <GoldenButton
              variant="luxury"
              icon={Plus}
              iconPosition="left"
              onClick={() => success("Deploy Agent", "Agent deployment coming soon!")}
            >
              Deploy Agent
            </GoldenButton>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <LuxuryCard variant="floating" className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-1">
                  Total Agents
                </p>
                <div className="text-3xl font-bold text-gray-900 dark:text-gray-100">
                  {stats.total}
                </div>
                <p className="text-sm text-blue-600 dark:text-blue-400 mt-1">
                  All systems ready
                </p>
              </div>
              <div className="p-3 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
                <Bot className="w-6 h-6 text-blue-600 dark:text-blue-400" />
              </div>
            </div>
          </LuxuryCard>

          <LuxuryCard variant="floating" className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-1">
                  Active Agents
                </p>
                <div className="text-3xl font-bold text-gray-900 dark:text-gray-100 flex items-center gap-2">
                  {stats.running}
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                </div>
                <p className="text-sm text-green-600 dark:text-green-400 mt-1">
                  Currently running
                </p>
              </div>
              <div className="p-3 bg-green-100 dark:bg-green-900/20 rounded-lg">
                <Activity className="w-6 h-6 text-green-600 dark:text-green-400" />
              </div>
            </div>
          </LuxuryCard>

          <LuxuryCard variant="floating" className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-1">
                  Idle Agents
                </p>
                <div className="text-3xl font-bold text-gray-900 dark:text-gray-100">
                  {stats.idle}
                </div>
                <p className="text-sm text-yellow-600 dark:text-yellow-400 mt-1">
                  Ready to deploy
                </p>
              </div>
              <div className="p-3 bg-yellow-100 dark:bg-yellow-900/20 rounded-lg">
                <Clock className="w-6 h-6 text-yellow-600 dark:text-yellow-400" />
              </div>
            </div>
          </LuxuryCard>

          <LuxuryCard variant="floating" className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-1">
                  Avg Performance
                </p>
                <div className="text-3xl font-bold text-gray-900 dark:text-gray-100">
                  {stats.avgPerformance}%
                </div>
                <p className="text-sm text-purple-600 dark:text-purple-400 mt-1">
                  Efficiency score
                </p>
              </div>
              <div className="p-3 bg-purple-100 dark:bg-purple-900/20 rounded-lg">
                <TrendingUp className="w-6 h-6 text-purple-600 dark:text-purple-400" />
              </div>
            </div>
          </LuxuryCard>
        </div>

        {/* Filters */}
        <LuxuryCard variant="floating" className="p-6">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search agents..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 pr-4 py-2 w-full bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
              />
            </div>
            
            <div className="flex items-center gap-2">
              <Filter className="w-4 h-4 text-gray-400" />
              <select
                value={filterType}
                onChange={(e) => setFilterType(e.target.value)}
                className="px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
              >
                {agentTypes.map(type => (
                  <option key={type} value={type}>
                    {type === 'all' ? 'All Types' : type}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-gray-400" />
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
              >
                {agentStatuses.map(status => (
                  <option key={status} value={status}>
                    {status === 'all' ? 'All Status' : status.charAt(0).toUpperCase() + status.slice(1)}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </LuxuryCard>

        {/* Agents Grid */}
        {filteredAgents.length === 0 ? (
          <EmptyStateCard
            icon={Bot}
            title="No agents found"
            description={agents.length === 0 
              ? "No agents are currently available"
              : "No agents match your current filters"
            }
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredAgents.map((agent) => (
              <LuxuryCard key={agent.id} variant="floating" className="p-6 group hover:shadow-lg transition-all duration-200">
                <div className="space-y-4">
                  
                  {/* Header */}
                  <div className="flex items-start justify-between">
                    <div className="flex items-center space-x-3">
                      <div className={`p-3 rounded-lg bg-gradient-to-br ${getAgentGradient(agent.type)} text-white shadow-lg`}>
                        {getAgentIcon(agent.type)}
                      </div>
                      <div className="flex-1">
                        <h3 className="font-semibold text-gray-900 dark:text-gray-100 group-hover:text-blue-600 transition-colors">
                          {agent.name}
                        </h3>
                        <p className="text-sm text-gray-500 dark:text-gray-400">{agent.type}</p>
                      </div>
                    </div>
                    <div className={`flex items-center gap-2 px-2 py-1 rounded-full text-xs font-medium border ${getStatusColor(agent.status)}`}>
                      {getStatusIcon(agent.status)}
                      <span>{agent.status}</span>
                    </div>
                  </div>

                  {/* Description */}
                  <p className="text-sm text-gray-600 dark:text-gray-300 leading-relaxed">
                    {agent.description}
                  </p>

                  {/* Metrics */}
                  <div className="grid grid-cols-3 gap-4 py-3 border-t border-gray-200 dark:border-gray-700">
                    <div className="text-center">
                      <div className="text-lg font-bold text-gray-900 dark:text-gray-100">
                        {agent.tasksCompleted.toLocaleString()}
                      </div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">Tasks</div>
                    </div>
                    <div className="text-center">
                      <div className="text-lg font-bold text-green-600 dark:text-green-400">
                        {agent.performanceScore}%
                      </div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">Score</div>
                    </div>
                    <div className="text-center">
                      <div className="text-lg font-bold text-blue-600 dark:text-blue-400">
                        {new Date(agent.lastActivity).toLocaleDateString()}
                      </div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">Last Active</div>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center justify-between pt-2">
                    <div className="flex items-center gap-2">
                      {agent.status === 'running' ? (
                        <button
                          onClick={() => handleAgentAction('stop', agent)}
                          className="flex items-center gap-2 px-3 py-1.5 bg-red-100 dark:bg-red-900/20 text-red-700 dark:text-red-400 rounded-lg hover:bg-red-200 dark:hover:bg-red-900/40 transition-colors text-sm"
                        >
                          <Pause className="w-3 h-3" />
                          Stop
                        </button>
                      ) : (
                        <button
                          onClick={() => handleAgentAction('start', agent)}
                          className="flex items-center gap-2 px-3 py-1.5 bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-400 rounded-lg hover:bg-green-200 dark:hover:bg-green-900/40 transition-colors text-sm"
                        >
                          <Play className="w-3 h-3" />
                          Start
                        </button>
                      )}
                    </div>
                    
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => success("Agent Details", `Viewing details for ${agent.name}`)}
                        className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                        title="View Details"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => success("Agent Settings", `Settings for ${agent.name} coming soon!`)}
                        className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                        title="Settings"
                      >
                        <Settings className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>
              </LuxuryCard>
            ))}
          </div>
        )}

      </div>
    </div>
  )
}