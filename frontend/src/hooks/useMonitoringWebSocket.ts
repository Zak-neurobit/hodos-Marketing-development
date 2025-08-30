'use client';

import { useEffect, useState, useCallback, useRef } from 'react';
import { WebSocketClient, WebSocketConfig } from '@/lib/websocket';

export interface AgentStatus {
  id: string;
  name: string;
  status: 'idle' | 'working' | 'error' | 'offline';
  currentTask?: string;
  performance: {
    cpu: number;
    memory: number;
    tasksCompleted: number;
    errorRate: number;
  };
  lastUpdated: string;
}

export interface SystemMetrics {
  timestamp: string;
  cpu: number;
  memory: number;
  activeConnections: number;
  requestsPerSecond: number;
  responseTime: number;
}

export interface AlertNotification {
  id: string;
  type: 'info' | 'warning' | 'error' | 'success';
  title: string;
  message: string;
  timestamp: string;
  agentId?: string;
  acknowledged: boolean;
}

export interface MonitoringData {
  agents: AgentStatus[];
  systemMetrics: SystemMetrics[];
  alerts: AlertNotification[];
  isConnected: boolean;
  connectionStatus: 'connecting' | 'connected' | 'disconnected' | 'error';
}

export function useMonitoringWebSocket(token: string, workspaceId?: string) {
  const [data, setData] = useState<MonitoringData>({
    agents: [],
    systemMetrics: [],
    alerts: [],
    isConnected: false,
    connectionStatus: 'disconnected'
  });

  const wsClient = useRef<WebSocketClient | null>(null);
  const metricsHistory = useRef<SystemMetrics[]>([]);
  const maxHistoryLength = 100; // Keep last 100 data points

  const updateAgentStatus = useCallback((message: { agent_id: string; status: 'idle' | 'working' | 'error' | 'offline'; current_task?: string }) => {
    setData(prev => ({
      ...prev,
      agents: prev.agents.map(agent => 
        agent.id === message.agent_id 
          ? { 
              ...agent, 
              status: message.status,
              currentTask: message.current_task,
              lastUpdated: new Date().toISOString()
            }
          : agent
      )
    }));
  }, []);

  const updateSystemMetrics = useCallback((message: { cpu?: number; memory?: number; active_connections?: number; requests_per_second?: number; response_time?: number }) => {
    const newMetric: SystemMetrics = {
      timestamp: new Date().toISOString(),
      cpu: message.cpu || Math.random() * 100,
      memory: message.memory || Math.random() * 100,
      activeConnections: message.active_connections || Math.floor(Math.random() * 50),
      requestsPerSecond: message.requests_per_second || Math.floor(Math.random() * 100),
      responseTime: message.response_time || Math.random() * 500
    };

    metricsHistory.current.push(newMetric);
    if (metricsHistory.current.length > maxHistoryLength) {
      metricsHistory.current.shift();
    }

    setData(prev => ({
      ...prev,
      systemMetrics: [...metricsHistory.current]
    }));
  }, []);

  const addAlert = useCallback((message: { id?: string; type?: string; title?: string; message?: string; agent_id?: string }) => {
    const newAlert: AlertNotification = {
      id: message.id || Math.random().toString(36),
      type: (message.type as 'info' | 'warning' | 'error' | 'success') || 'info',
      title: message.title || 'System Notification',
      message: message.message || 'No message provided',
      timestamp: new Date().toISOString(),
      agentId: message.agent_id,
      acknowledged: false
    };

    setData(prev => ({
      ...prev,
      alerts: [newAlert, ...prev.alerts].slice(0, 50) // Keep last 50 alerts
    }));
  }, []);

  const acknowledgeAlert = useCallback((alertId: string) => {
    setData(prev => ({
      ...prev,
      alerts: prev.alerts.map(alert =>
        alert.id === alertId ? { ...alert, acknowledged: true } : alert
      )
    }));
  }, []);

  const sendAgentCommand = useCallback((agentId: string, command: string, params?: Record<string, unknown>) => {
    if (wsClient.current?.isConnected) {
      wsClient.current.sendAgentCommand(agentId, command, params);
    }
  }, []);

  useEffect(() => {
    // Initialize WebSocket connection
    const wsConfig: WebSocketConfig = {
      url: 'ws://localhost:8765',
      token,
      workspaceId,
      reconnectInterval: 3000,
      maxReconnectAttempts: 10,
      heartbeatInterval: 15000
    };
    
    wsClient.current = new WebSocketClient(wsConfig);
    
    const client = wsClient.current;

    // Connection events
    client.on('connected', () => {
      setData(prev => ({ ...prev, isConnected: true, connectionStatus: 'connected' }));
      
      // Subscribe to monitoring channels
      client.subscribe('agents', 'all');
      client.subscribe('system', 'metrics');
      client.subscribe('alerts', 'all');
    });

    client.on('disconnected', () => {
      setData(prev => ({ ...prev, isConnected: false, connectionStatus: 'disconnected' }));
    });

    client.on('error', () => {
      setData(prev => ({ ...prev, connectionStatus: 'error' }));
    });

    // Message handlers
    client.on('agent:status', updateAgentStatus);
    client.on('system:metrics', updateSystemMetrics);
    client.on('system:alert', addAlert);
    client.on('notification', addAlert);

    // Initialize with mock data for development
    const initializeMockData = () => {
      const mockAgents: AgentStatus[] = [
        {
          id: 'marketing-crew',
          name: 'Marketing Crew',
          status: 'working',
          currentTask: 'Optimizing Facebook ad campaigns',
          performance: {
            cpu: 45,
            memory: 62,
            tasksCompleted: 1247,
            errorRate: 0.2
          },
          lastUpdated: new Date().toISOString()
        },
        {
          id: 'ghl-automation',
          name: 'GHL Automation',
          status: 'idle',
          currentTask: undefined,
          performance: {
            cpu: 12,
            memory: 28,
            tasksCompleted: 892,
            errorRate: 0.1
          },
          lastUpdated: new Date().toISOString()
        },
        {
          id: 'youtube-ads',
          name: 'YouTube Ads Agent',
          status: 'working',
          currentTask: 'Analyzing video performance data',
          performance: {
            cpu: 67,
            memory: 84,
            tasksCompleted: 567,
            errorRate: 0.3
          },
          lastUpdated: new Date().toISOString()
        },
        {
          id: 'retargeting-strategist',
          name: 'Retargeting Strategist',
          status: 'error',
          currentTask: 'Failed to connect to Facebook API',
          performance: {
            cpu: 15,
            memory: 35,
            tasksCompleted: 234,
            errorRate: 2.1
          },
          lastUpdated: new Date().toISOString()
        }
      ];

      setData(prev => ({ ...prev, agents: mockAgents }));
    };

    // Start connection
    setData(prev => ({ ...prev, connectionStatus: 'connecting' }));
    client.connect();
    
    // Initialize with mock data
    initializeMockData();

    // Simulate real-time updates for development
    const metricsInterval = setInterval(() => {
      updateSystemMetrics({
        cpu: Math.random() * 100,
        memory: Math.random() * 100,
        active_connections: Math.floor(Math.random() * 50) + 10,
        requests_per_second: Math.floor(Math.random() * 100) + 20,
        response_time: Math.random() * 500 + 50
      });
    }, 5000);

    return () => {
      clearInterval(metricsInterval);
      client.disconnect();
      wsClient.current = null;
    };
  }, [token, workspaceId, updateAgentStatus, updateSystemMetrics, addAlert]);

  return {
    ...data,
    acknowledgeAlert,
    sendAgentCommand,
    wsClient: wsClient.current
  };
}