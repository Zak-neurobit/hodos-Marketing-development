'use client';

import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { Button } from '@/components/ui/button';
import { useMonitoringWebSocket, type AgentStatus } from '@/hooks/useMonitoringWebSocket';
import {
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area
} from 'recharts';
import {
  Activity,
  Cpu,
  HardDrive,
  Network,
  Zap,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  Play,
  Pause,
  RotateCcw,
  Settings,
  Globe,
  Users,
  TrendingUp,
  Wifi,
  WifiOff
} from 'lucide-react';

const COLORS = {
  primary: '#00D4FF', // Tesla blue
  secondary: '#FF6B35', // SpaceX orange
  success: '#00FF88',
  warning: '#FFD700',
  error: '#FF4757',
  background: '#0A0A0A',
  surface: '#1A1A1A',
  border: '#2A2A2A'
};

const CHART_COLORS = ['#00D4FF', '#FF6B35', '#00FF88', '#FFD700', '#FF4757', '#9B59B6'];

export default function MonitoringDashboard() {
  const [currentUser] = useState({ token: 'demo-token' }); // Mock user for demo
  const monitoring = useMonitoringWebSocket(currentUser.token);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'working': return COLORS.primary;
      case 'idle': return COLORS.success;
      case 'error': return COLORS.error;
      case 'offline': return '#666';
      default: return '#666';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'working': return <Activity className="w-4 h-4" style={{ color: COLORS.primary }} />;
      case 'idle': return <CheckCircle className="w-4 h-4" style={{ color: COLORS.success }} />;
      case 'error': return <XCircle className="w-4 h-4" style={{ color: COLORS.error }} />;
      case 'offline': return <WifiOff className="w-4 h-4 text-gray-500" />;
      default: return <Clock className="w-4 h-4 text-gray-400" />;
    }
  };

  const AgentCard = ({ agent }: { agent: AgentStatus }) => (
    <Card className="metric-card hover:glow-effect transition-all duration-300 group">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="status-indicator">
              {getStatusIcon(agent.status)}
            </div>
            <CardTitle className="text-white text-sm font-medium data-grid">{agent.name}</CardTitle>
          </div>
          <Badge 
            variant="outline" 
            className={`text-xs transition-all duration-300 ${agent.status === 'working' ? 'pulse-glow' : ''}`}
            style={{ 
              borderColor: getStatusColor(agent.status),
              color: getStatusColor(agent.status),
              backgroundColor: `${getStatusColor(agent.status)}15`
            }}
          >
            {agent.status.toUpperCase()}
          </Badge>
        </div>
        {agent.currentTask && (
          <p className="text-xs text-gray-400 mt-1 italic">{agent.currentTask}</p>
        )}
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4 text-xs">
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-gray-400">CPU</span>
              <span className="text-white">{agent.performance.cpu.toFixed(1)}%</span>
            </div>
            <Progress value={agent.performance.cpu} className="h-1" />
          </div>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-gray-400">Memory</span>
              <span className="text-white">{agent.performance.memory.toFixed(1)}%</span>
            </div>
            <Progress value={agent.performance.memory} className="h-1" />
          </div>
        </div>
        
        <Separator className="bg-gray-800" />
        
        <div className="grid grid-cols-2 gap-4 text-xs">
          <div>
            <div className="text-gray-400">Tasks Completed</div>
            <div className="text-white font-mono">{agent.performance.tasksCompleted.toLocaleString()}</div>
          </div>
          <div>
            <div className="text-gray-400">Error Rate</div>
            <div 
              className="font-mono"
              style={{ color: agent.performance.errorRate > 1 ? COLORS.error : COLORS.success }}
            >
              {agent.performance.errorRate.toFixed(1)}%
            </div>
          </div>
        </div>
        
        <div className="flex gap-2 pt-2">
          <Button 
            size="sm" 
            variant="outline"
            className="flex-1 text-xs h-6 border-gray-700 hover:border-gray-600"
            onClick={() => monitoring.sendAgentCommand(agent.id, agent.status === 'working' ? 'pause' : 'start')}
          >
            {agent.status === 'working' ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
          </Button>
          <Button 
            size="sm" 
            variant="outline"
            className="flex-1 text-xs h-6 border-gray-700 hover:border-gray-600"
            onClick={() => monitoring.sendAgentCommand(agent.id, 'restart')}
          >
            <RotateCcw className="w-3 h-3" />
          </Button>
          <Button 
            size="sm" 
            variant="outline"
            className="flex-1 text-xs h-6 border-gray-700 hover:border-gray-600"
          >
            <Settings className="w-3 h-3" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );

  const SystemHealthCard = () => {
    const latestMetrics = monitoring.systemMetrics[monitoring.systemMetrics.length - 1];
    
    return (
      <Card className="metric-card glow-effect">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2 data-grid">
            <Zap className="w-5 h-5 pulse-glow" style={{ color: COLORS.primary }} />
            SYSTEM HEALTH
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="text-center p-4 rounded-lg bg-black/40 border border-gray-800 hover:border-gray-600 transition-all">
              <Cpu className="w-8 h-8 mx-auto mb-2" style={{ color: COLORS.primary }} />
              <div className="text-2xl font-mono text-white">{latestMetrics?.cpu.toFixed(1) || '0.0'}%</div>
              <div className="text-xs text-gray-400 uppercase tracking-wider">CPU Usage</div>
            </div>
            <div className="text-center p-4 rounded-lg bg-black/40 border border-gray-800 hover:border-gray-600 transition-all">
              <HardDrive className="w-8 h-8 mx-auto mb-2" style={{ color: COLORS.secondary }} />
              <div className="text-2xl font-mono text-white">{latestMetrics?.memory.toFixed(1) || '0.0'}%</div>
              <div className="text-xs text-gray-400 uppercase tracking-wider">Memory</div>
            </div>
            <div className="text-center p-4 rounded-lg bg-black/40 border border-gray-800 hover:border-gray-600 transition-all">
              <Network className="w-8 h-8 mx-auto mb-2" style={{ color: COLORS.success }} />
              <div className="text-2xl font-mono text-white">{latestMetrics?.activeConnections || 0}</div>
              <div className="text-xs text-gray-400 uppercase tracking-wider">Connections</div>
            </div>
            <div className="text-center p-4 rounded-lg bg-black/40 border border-gray-800 hover:border-gray-600 transition-all">
              <TrendingUp className="w-8 h-8 mx-auto mb-2" style={{ color: COLORS.warning }} />
              <div className="text-2xl font-mono text-white">{latestMetrics?.requestsPerSecond || 0}</div>
              <div className="text-xs text-gray-400 uppercase tracking-wider">Req/sec</div>
            </div>
          </div>
        </CardContent>
      </Card>
    );
  };

  const AlertsPanel = () => {
    const unacknowledgedAlerts = monitoring.alerts.filter(alert => !alert.acknowledged);
    
    return (
      <Card className="metric-card">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-white flex items-center gap-2 data-grid">
              <AlertTriangle className="w-5 h-5" style={{ color: COLORS.warning }} />
              ALERTS ({unacknowledgedAlerts.length})
            </CardTitle>
            <Button 
              size="sm" 
              variant="outline"
              className="text-xs border-gray-700 hover:border-gray-500 hover:bg-gray-800/50"
              onClick={() => monitoring.alerts.forEach(alert => monitoring.acknowledgeAlert(alert.id))}
            >
              Clear All
            </Button>
          </div>
        </CardHeader>
        <CardContent className="max-h-80 overflow-y-auto space-y-2 custom-scrollbar">
          {monitoring.alerts.slice(0, 10).map((alert) => (
            <Alert 
              key={alert.id} 
              className={`bg-black/50 border-l-4 ${
                alert.acknowledged ? 'opacity-50' : ''
              }`}
              style={{ 
                borderLeftColor: alert.type === 'error' ? COLORS.error : 
                                alert.type === 'warning' ? COLORS.warning :
                                alert.type === 'success' ? COLORS.success : COLORS.primary
              }}
            >
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-medium text-white text-sm">{alert.title}</div>
                  <AlertDescription className="text-gray-400 text-xs">
                    {alert.message}
                  </AlertDescription>
                  <div className="text-xs text-gray-500 mt-1">
                    {new Date(alert.timestamp).toLocaleTimeString()}
                  </div>
                </div>
                {!alert.acknowledged && (
                  <Button 
                    size="sm" 
                    variant="ghost"
                    className="text-xs h-6 px-2"
                    onClick={() => monitoring.acknowledgeAlert(alert.id)}
                  >
                    Ack
                  </Button>
                )}
              </div>
            </Alert>
          ))}
          {monitoring.alerts.length === 0 && (
            <div className="text-center text-gray-500 py-8">
              <CheckCircle className="w-12 h-12 mx-auto mb-2" />
              <div>All systems operational</div>
            </div>
          )}
        </CardContent>
      </Card>
    );
  };

  const PerformanceCharts = () => (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* System Metrics Line Chart */}
      <Card className="metric-card hover:glow-effect transition-all duration-300">
        <CardHeader>
          <CardTitle className="text-white data-grid">SYSTEM PERFORMANCE</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={monitoring.systemMetrics.slice(-20)}>
              <defs>
                <linearGradient id="cpuGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={COLORS.primary} stopOpacity={0.3}/>
                  <stop offset="95%" stopColor={COLORS.primary} stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="memoryGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={COLORS.secondary} stopOpacity={0.3}/>
                  <stop offset="95%" stopColor={COLORS.secondary} stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#333" />
              <XAxis 
                dataKey="timestamp" 
                tickFormatter={(value) => new Date(value).toLocaleTimeString().slice(0, 5)}
                stroke="#666"
                fontSize={10}
              />
              <YAxis stroke="#666" fontSize={10} />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: '#1A1A1A', 
                  border: '1px solid #333',
                  borderRadius: '8px',
                  color: '#fff'
                }}
              />
              <Area
                type="monotone"
                dataKey="cpu"
                stroke={COLORS.primary}
                fillOpacity={1}
                fill="url(#cpuGradient)"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="memory"
                stroke={COLORS.secondary}
                fillOpacity={1}
                fill="url(#memoryGradient)"
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Agent Status Distribution */}
      <Card className="metric-card hover:glow-effect transition-all duration-300">
        <CardHeader>
          <CardTitle className="text-white data-grid">AGENT STATUS DISTRIBUTION</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={[
                  { name: 'Working', value: monitoring.agents.filter(a => a.status === 'working').length },
                  { name: 'Idle', value: monitoring.agents.filter(a => a.status === 'idle').length },
                  { name: 'Error', value: monitoring.agents.filter(a => a.status === 'error').length },
                  { name: 'Offline', value: monitoring.agents.filter(a => a.status === 'offline').length }
                ]}
                cx="50%"
                cy="50%"
                outerRadius={100}
                dataKey="value"
                stroke="none"
              >
                {CHART_COLORS.map((color, index) => (
                  <Cell key={`cell-${index}`} fill={color} />
                ))}
              </Pie>
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: '#1A1A1A', 
                  border: '1px solid #333',
                  borderRadius: '8px',
                  color: '#fff'
                }}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex justify-center gap-4 mt-4 text-xs">
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: CHART_COLORS[0] }}></div>
              <span className="text-gray-400">Working</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: CHART_COLORS[1] }}></div>
              <span className="text-gray-400">Idle</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: CHART_COLORS[2] }}></div>
              <span className="text-gray-400">Error</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: CHART_COLORS[3] }}></div>
              <span className="text-gray-400">Offline</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );

  return (
    <div className="min-h-screen mission-control-bg text-white p-6">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white mb-2 data-grid">MISSION CONTROL</h1>
            <p className="text-gray-400">Real-time agent monitoring and system health</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              {monitoring.isConnected ? (
                <Wifi className="w-5 h-5" style={{ color: COLORS.success }} />
              ) : (
                <WifiOff className="w-5 h-5" style={{ color: COLORS.error }} />
              )}
              <Badge 
                variant="outline"
                className="text-xs"
                style={{
                  borderColor: monitoring.isConnected ? COLORS.success : COLORS.error,
                  color: monitoring.isConnected ? COLORS.success : COLORS.error
                }}
              >
                {monitoring.connectionStatus.toUpperCase()}
              </Badge>
            </div>
            <div className="text-xs text-gray-500">
              Last updated: {new Date().toLocaleTimeString()}
            </div>
          </div>
        </div>
      </div>

      {/* System Health Overview */}
      <div className="mb-8">
        <div className="grid-pattern p-1 rounded-lg">
          <SystemHealthCard />
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-4 gap-6">
        {/* Agents Grid */}
        <div className="xl:col-span-2 space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold text-white data-grid">AI AGENTS</h2>
            <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-black/40 border border-gray-800">
              <Users className="w-4 h-4 text-gray-400" />
              <span className="text-sm text-gray-400 data-grid">{monitoring.agents.length} ACTIVE</span>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {monitoring.agents.map((agent) => (
              <AgentCard key={agent.id} agent={agent} />
            ))}
          </div>
        </div>

        {/* Alerts Panel */}
        <div className="xl:col-span-2">
          <AlertsPanel />
        </div>
      </div>

      {/* Performance Charts */}
      <div className="mt-8">
        <h2 className="text-xl font-semibold text-white mb-6 data-grid">PERFORMANCE ANALYTICS</h2>
        <PerformanceCharts />
      </div>

      {/* Regional Activity Heat Map Placeholder */}
      <div className="mt-8">
        <Card className="metric-card">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2 data-grid">
              <Globe className="w-5 h-5" style={{ color: COLORS.primary }} />
              REGIONAL ACTIVITY
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64 flex items-center justify-center text-gray-500">
              <div className="text-center">
                <Globe className="w-16 h-16 mx-auto mb-4 opacity-30" />
                <div>Regional heat map visualization</div>
                <div className="text-sm">Coming soon</div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Connection Status Debug (Development only) */}
      {process.env.NODE_ENV === 'development' && (
        <div className="mt-8">
          <Card className="metric-card">
            <CardHeader>
              <CardTitle className="text-white text-sm data-grid">DEBUG INFO</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-xs text-gray-400 space-y-1">
                <div>Connection Status: {monitoring.connectionStatus}</div>
                <div>Agents: {monitoring.agents.length}</div>
                <div>Metrics Points: {monitoring.systemMetrics.length}</div>
                <div>Alerts: {monitoring.alerts.length}</div>
                <div>WebSocket URL: ws://localhost:8765</div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}