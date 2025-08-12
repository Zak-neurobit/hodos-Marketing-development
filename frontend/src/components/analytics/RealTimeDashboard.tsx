import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Grid,
  Paper,
  Typography,
  Card,
  CardContent,
  CircularProgress,
  Alert,
  IconButton,
  Tooltip,
  Chip,
  Switch,
  FormControlLabel,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  Timeline as TimelineIcon,
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon,
  Speed as SpeedIcon,
  Notifications as NotificationsIcon,
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as ChartTooltip,
  ResponsiveContainer,
  Legend,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { format } from 'date-fns';
import { useAuth } from '../../contexts/AuthContext';
import { useSnackbar } from 'notistack';

interface MetricData {
  timestamp: string;
  value: number;
  metric: string;
}

interface CampaignMetrics {
  id: string;
  name: string;
  platform: string;
  status: string;
  metrics: {
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
    ctr: number;
    cpc: number;
    cpa: number;
    roas: number;
  };
}

interface DashboardData {
  workspace_id: string;
  summary: {
    active_campaigns: number;
    total_spend_today: number;
    total_conversions_today: number;
    average_roas: number;
    trend: number;
  };
  real_time: {
    current_stats: Record<string, any>;
    recent_updates: MetricData[];
    aggregated_metrics: Record<string, any[]>;
  };
  campaigns: CampaignMetrics[];
  trending: Array<{
    metric: string;
    trend: 'up' | 'down';
    percentage: number;
    description: string;
  }>;
  alerts: Array<{
    id: string;
    type: string;
    severity: string;
    message: string;
    timestamp: string;
  }>;
}

interface RealTimeDashboardProps {
  workspaceId: string;
}

const METRIC_COLORS = {
  impressions: '#8884d8',
  clicks: '#82ca9d',
  conversions: '#ffc658',
  spend: '#ff7c7c',
  ctr: '#8dd1e1',
  cpc: '#d084d0',
  cpa: '#82d982',
  roas: '#ffb347',
};

const RealTimeDashboard: React.FC<RealTimeDashboardProps> = ({ workspaceId }) => {
  const { token } = useAuth();
  const { enqueueSnackbar } = useSnackbar();
  const wsRef = useRef<WebSocket | null>(null);
  
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [connected, setConnected] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [selectedInterval, setSelectedInterval] = useState('MINUTE');
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>([
    'impressions',
    'clicks',
    'conversions',
    'spend',
  ]);

  const connectWebSocket = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    const wsUrl = `${process.env.REACT_APP_WS_URL}/ws/analytics/${workspaceId}?token=${token}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log('WebSocket connected');
      setConnected(true);
      enqueueSnackbar('Connected to real-time analytics', { variant: 'success' });
    };

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      
      switch (message.type) {
        case 'dashboard_init':
          setDashboardData(message.data);
          setLoading(false);
          break;
          
        case 'metric_update':
          handleMetricUpdate(message.data);
          break;
          
        case 'alert':
          handleAlert(message.data);
          break;
          
        case 'pong':
          // Heartbeat response
          break;
          
        default:
          console.log('Unknown message type:', message.type);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      enqueueSnackbar('Connection error', { variant: 'error' });
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setConnected(false);
      
      // Reconnect after 5 seconds if auto-refresh is enabled
      if (autoRefresh) {
        setTimeout(connectWebSocket, 5000);
      }
    };

    wsRef.current = ws;

    // Send heartbeat every 30 seconds
    const heartbeatInterval = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'ping' }));
      }
    }, 30000);

    return () => {
      clearInterval(heartbeatInterval);
    };
  }, [workspaceId, token, autoRefresh, enqueueSnackbar]);

  const handleMetricUpdate = (update: any) => {
    setDashboardData((prev) => {
      if (!prev) return null;
      
      // Update recent updates
      const newRecentUpdates = [
        ...prev.real_time.recent_updates,
        update,
      ].slice(-100); // Keep last 100 updates
      
      // Update current stats
      const currentStats = { ...prev.real_time.current_stats };
      if (currentStats[update.metric]) {
        currentStats[update.metric].current = update.value;
      }
      
      return {
        ...prev,
        real_time: {
          ...prev.real_time,
          recent_updates: newRecentUpdates,
          current_stats: currentStats,
        },
      };
    });
  };

  const handleAlert = (alert: any) => {
    enqueueSnackbar(alert.message, {
      variant: alert.severity === 'error' ? 'error' : 'warning',
      autoHideDuration: 10000,
    });
    
    setDashboardData((prev) => {
      if (!prev) return null;
      
      return {
        ...prev,
        alerts: [alert, ...prev.alerts].slice(0, 10), // Keep last 10 alerts
      };
    });
  };

  const requestMetrics = (metrics: string[], interval: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'get_metrics',
          metrics,
          interval,
          duration: 3600, // Last hour
        })
      );
    }
  };

  useEffect(() => {
    connectWebSocket();
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connectWebSocket]);

  useEffect(() => {
    requestMetrics(selectedMetrics, selectedInterval);
  }, [selectedMetrics, selectedInterval]);

  const formatNumber = (num: number, decimals = 0): string => {
    if (num >= 1000000) {
      return `${(num / 1000000).toFixed(decimals)}M`;
    } else if (num >= 1000) {
      return `${(num / 1000).toFixed(decimals)}K`;
    }
    return num.toFixed(decimals);
  };

  const formatCurrency = (amount: number): string => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(amount);
  };

  const getMetricChartData = () => {
    if (!dashboardData?.real_time.recent_updates) return [];
    
    const groupedData: Record<string, any> = {};
    
    dashboardData.real_time.recent_updates.forEach((update) => {
      const time = format(new Date(update.timestamp), 'HH:mm:ss');
      if (!groupedData[time]) {
        groupedData[time] = { time };
      }
      groupedData[time][update.metric] = update.value;
    });
    
    return Object.values(groupedData);
  };

  if (loading) {
    return (
      <Box
        display="flex"
        justifyContent="center"
        alignItems="center"
        minHeight="400px"
      >
        <CircularProgress />
      </Box>
    );
  }

  if (!dashboardData) {
    return (
      <Alert severity="error">
        Failed to load dashboard data. Please refresh the page.
      </Alert>
    );
  }

  const chartData = getMetricChartData();

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1">
          Real-Time Analytics Dashboard
        </Typography>
        
        <Box display="flex" alignItems="center" gap={2}>
          <Chip
            icon={connected ? <SpeedIcon /> : <RefreshIcon />}
            label={connected ? 'Connected' : 'Disconnected'}
            color={connected ? 'success' : 'error'}
            size="small"
          />
          
          <FormControlLabel
            control={
              <Switch
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
              />
            }
            label="Auto-refresh"
          />
          
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>Interval</InputLabel>
            <Select
              value={selectedInterval}
              onChange={(e) => setSelectedInterval(e.target.value)}
              label="Interval"
            >
              <MenuItem value="SECOND">Second</MenuItem>
              <MenuItem value="MINUTE">Minute</MenuItem>
              <MenuItem value="FIVE_MINUTES">5 Minutes</MenuItem>
              <MenuItem value="HOUR">Hour</MenuItem>
            </Select>
          </FormControl>
          
          <Tooltip title="Refresh">
            <IconButton onClick={connectWebSocket}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      {/* Summary Cards */}
      <Grid container spacing={3} mb={3}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Active Campaigns
              </Typography>
              <Typography variant="h4">
                {dashboardData.summary.active_campaigns}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Today's Spend
              </Typography>
              <Typography variant="h4">
                {formatCurrency(dashboardData.summary.total_spend_today)}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Today's Conversions
              </Typography>
              <Typography variant="h4">
                {formatNumber(dashboardData.summary.total_conversions_today)}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Average ROAS
              </Typography>
              <Box display="flex" alignItems="center">
                <Typography variant="h4">
                  {dashboardData.summary.average_roas.toFixed(2)}x
                </Typography>
                {dashboardData.summary.trend !== 0 && (
                  <Chip
                    size="small"
                    icon={
                      dashboardData.summary.trend > 0 ? (
                        <TrendingUpIcon />
                      ) : (
                        <TrendingDownIcon />
                      )
                    }
                    label={`${Math.abs(dashboardData.summary.trend)}%`}
                    color={dashboardData.summary.trend > 0 ? 'success' : 'error'}
                    sx={{ ml: 1 }}
                  />
                )}
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Real-Time Chart */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          Real-Time Metrics
        </Typography>
        
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" />
            <YAxis />
            <ChartTooltip />
            <Legend />
            
            {selectedMetrics.map((metric) => (
              <Line
                key={metric}
                type="monotone"
                dataKey={metric}
                stroke={METRIC_COLORS[metric as keyof typeof METRIC_COLORS]}
                strokeWidth={2}
                dot={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </Paper>

      {/* Campaign Performance Grid */}
      <Grid container spacing={3} mb={3}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Top Campaigns
            </Typography>
            
            <Box sx={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: 'left', padding: '8px' }}>Campaign</th>
                    <th style={{ textAlign: 'right', padding: '8px' }}>Impressions</th>
                    <th style={{ textAlign: 'right', padding: '8px' }}>Clicks</th>
                    <th style={{ textAlign: 'right', padding: '8px' }}>CTR</th>
                    <th style={{ textAlign: 'right', padding: '8px' }}>Conversions</th>
                    <th style={{ textAlign: 'right', padding: '8px' }}>ROAS</th>
                  </tr>
                </thead>
                <tbody>
                  {dashboardData.campaigns.map((campaign) => (
                    <tr key={campaign.id}>
                      <td style={{ padding: '8px' }}>
                        <Box>
                          <Typography variant="body2">{campaign.name}</Typography>
                          <Typography variant="caption" color="textSecondary">
                            {campaign.platform}
                          </Typography>
                        </Box>
                      </td>
                      <td style={{ textAlign: 'right', padding: '8px' }}>
                        {formatNumber(campaign.metrics.impressions)}
                      </td>
                      <td style={{ textAlign: 'right', padding: '8px' }}>
                        {formatNumber(campaign.metrics.clicks)}
                      </td>
                      <td style={{ textAlign: 'right', padding: '8px' }}>
                        {campaign.metrics.ctr.toFixed(2)}%
                      </td>
                      <td style={{ textAlign: 'right', padding: '8px' }}>
                        {campaign.metrics.conversions}
                      </td>
                      <td style={{ textAlign: 'right', padding: '8px' }}>
                        <Chip
                          label={`${campaign.metrics.roas.toFixed(2)}x`}
                          size="small"
                          color={campaign.metrics.roas >= 3 ? 'success' : 'default'}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Box>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Trending Metrics
            </Typography>
            
            <Box display="flex" flexDirection="column" gap={2}>
              {dashboardData.trending.map((trend, index) => (
                <Box
                  key={index}
                  display="flex"
                  justifyContent="space-between"
                  alignItems="center"
                  p={1}
                  bgcolor="background.default"
                  borderRadius={1}
                >
                  <Box>
                    <Typography variant="body2" fontWeight="medium">
                      {trend.metric.toUpperCase()}
                    </Typography>
                    <Typography variant="caption" color="textSecondary">
                      {trend.description}
                    </Typography>
                  </Box>
                  <Chip
                    icon={
                      trend.trend === 'up' ? (
                        <TrendingUpIcon />
                      ) : (
                        <TrendingDownIcon />
                      )
                    }
                    label={`${Math.abs(trend.percentage)}%`}
                    color={trend.trend === 'up' ? 'success' : 'error'}
                    size="small"
                  />
                </Box>
              ))}
            </Box>
          </Paper>
        </Grid>
      </Grid>

      {/* Alerts */}
      {dashboardData.alerts.length > 0 && (
        <Paper sx={{ p: 3 }}>
          <Box display="flex" alignItems="center" mb={2}>
            <NotificationsIcon sx={{ mr: 1 }} />
            <Typography variant="h6">Recent Alerts</Typography>
          </Box>
          
          <Box display="flex" flexDirection="column" gap={1}>
            {dashboardData.alerts.slice(0, 5).map((alert) => (
              <Alert
                key={alert.id}
                severity={alert.severity as any}
                onClose={() => {
                  // Handle alert dismissal
                }}
              >
                <Box>
                  <Typography variant="body2">{alert.message}</Typography>
                  <Typography variant="caption" color="textSecondary">
                    {format(new Date(alert.timestamp), 'HH:mm:ss')}
                  </Typography>
                </Box>
              </Alert>
            ))}
          </Box>
        </Paper>
      )}
    </Box>
  );
};

export default RealTimeDashboard;