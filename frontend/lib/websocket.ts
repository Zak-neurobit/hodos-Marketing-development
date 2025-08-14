/**
 * WebSocket Client for Real-time Updates
 * Handles connection, reconnection, and message routing
 */

import { EventEmitter } from 'events';
import type { AgentCommandParams } from '@/types';

export interface WebSocketConfig {
  url: string;
  token: string;
  workspaceId?: string;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  heartbeatInterval?: number;
}

export interface WebSocketMessage {
  type: string;
  channel?: string;
  entity_id?: string;
  campaign_id?: string;
  agent_id?: string;
  command?: string;
  params?: unknown;
  metric_type?: string;
  [key: string]: unknown;
}

export enum MessageType {
  // Campaign updates
  CAMPAIGN_METRICS = 'campaign_metrics',
  CAMPAIGN_STATUS = 'campaign_status',
  CAMPAIGN_ALERT = 'campaign_alert',
  
  // AI Agent updates
  AGENT_STATUS = 'agent_status',
  AGENT_TASK = 'agent_task',
  AGENT_INSIGHT = 'agent_insight',
  
  // System notifications
  NOTIFICATION = 'notification',
  SYSTEM_ALERT = 'system_alert',
  
  // Real-time analytics
  ANALYTICS_UPDATE = 'analytics_update',
  CONVERSION_EVENT = 'conversion_event',
  
  // Collaboration
  USER_ACTIVITY = 'user_activity',
  WORKSPACE_UPDATE = 'workspace_update',
}

export class WebSocketClient extends EventEmitter {
  private ws: WebSocket | null = null;
  private config: WebSocketConfig;
  private reconnectAttempts = 0;
  private reconnectTimer: NodeJS.Timeout | null = null;
  private heartbeatTimer: NodeJS.Timeout | null = null;
  private isIntentionallyClosed = false;
  private messageQueue: WebSocketMessage[] = [];
  private subscriptions = new Set<string>();

  constructor(config: WebSocketConfig) {
    super();
    this.config = {
      reconnectInterval: 5000,
      maxReconnectAttempts: 10,
      heartbeatInterval: 30000,
      ...config,
    };
  }

  /**
   * Connect to WebSocket server
   */
  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      return;
    }

    this.isIntentionallyClosed = false;
    
    const params = new URLSearchParams({
      token: this.config.token,
      ...(this.config.workspaceId && { workspace_id: this.config.workspaceId }),
    });

    const wsUrl = `${this.config.url}?${params.toString()}`;
    
    try {
      this.ws = new WebSocket(wsUrl);
      this.setupEventHandlers();
    } catch (error) {
      console.error('WebSocket connection error:', error);
      this.scheduleReconnect();
    }
  }

  /**
   * Disconnect from WebSocket server
   */
  disconnect(): void {
    this.isIntentionallyClosed = true;
    this.cleanup();
    
    if (this.ws) {
      this.ws.close(1000, 'Client disconnect');
      this.ws = null;
    }
  }

  /**
   * Send message to server
   */
  send(message: WebSocketMessage): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      // Queue message for when connection is restored
      this.messageQueue.push(message);
    }
  }

  /**
   * Subscribe to specific updates
   */
  subscribe(channel: string, entityId: string): void {
    const subscriptionKey = `${channel}:${entityId}`;
    
    if (this.subscriptions.has(subscriptionKey)) {
      return;
    }

    this.subscriptions.add(subscriptionKey);
    
    this.send({
      type: 'subscribe',
      channel,
      entity_id: entityId,
    });
  }

  /**
   * Unsubscribe from updates
   */
  unsubscribe(channel: string, entityId: string): void {
    const subscriptionKey = `${channel}:${entityId}`;
    
    if (!this.subscriptions.has(subscriptionKey)) {
      return;
    }

    this.subscriptions.delete(subscriptionKey);
    
    this.send({
      type: 'unsubscribe',
      channel,
      entity_id: entityId,
    });
  }

  /**
   * Request specific metrics
   */
  requestMetrics(campaignId: string, metricType: string): void {
    this.send({
      type: 'get_metrics',
      campaign_id: campaignId,
      metric_type: metricType,
    });
  }

  /**
   * Send command to AI agent
   */
  sendAgentCommand(agentId: string, command: string, params?: AgentCommandParams): void {
    this.send({
      type: 'agent_command',
      agent_id: agentId,
      command,
      params: params || {},
    });
  }

  private setupEventHandlers(): void {
    if (!this.ws) return;

    this.ws.onopen = () => {
      console.log('WebSocket connected');
      this.reconnectAttempts = 0;
      this.emit('connected');
      
      // Start heartbeat
      this.startHeartbeat();
      
      // Send queued messages
      this.flushMessageQueue();
      
      // Restore subscriptions
      this.restoreSubscriptions();
    };

    this.ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data) as WebSocketMessage;
        this.handleMessage(message);
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      this.emit('error', error);
    };

    this.ws.onclose = (event) => {
      console.log('WebSocket disconnected:', event.code, event.reason);
      this.emit('disconnected', { code: event.code, reason: event.reason });
      
      this.cleanup();
      
      if (!this.isIntentionallyClosed) {
        this.scheduleReconnect();
      }
    };
  }

  private handleMessage(message: WebSocketMessage): void {
    // Emit generic message event
    this.emit('message', message);
    
    // Emit specific event based on message type
    switch (message.type) {
      case MessageType.CAMPAIGN_METRICS:
        this.emit('campaign:metrics', message);
        break;
        
      case MessageType.CAMPAIGN_STATUS:
        this.emit('campaign:status', message);
        break;
        
      case MessageType.CAMPAIGN_ALERT:
        this.emit('campaign:alert', message);
        break;
        
      case MessageType.AGENT_STATUS:
        this.emit('agent:status', message);
        break;
        
      case MessageType.AGENT_TASK:
        this.emit('agent:task', message);
        break;
        
      case MessageType.AGENT_INSIGHT:
        this.emit('agent:insight', message);
        break;
        
      case MessageType.NOTIFICATION:
        this.emit('notification', message);
        break;
        
      case MessageType.SYSTEM_ALERT:
        this.emit('system:alert', message);
        break;
        
      case MessageType.ANALYTICS_UPDATE:
        this.emit('analytics:update', message);
        break;
        
      case MessageType.CONVERSION_EVENT:
        this.emit('conversion', message);
        break;
        
      case MessageType.USER_ACTIVITY:
        this.emit('activity', message);
        break;
        
      case MessageType.WORKSPACE_UPDATE:
        this.emit('workspace:update', message);
        break;
        
      case 'pong':
        // Heartbeat response
        break;
        
      default:
        console.log('Unknown message type:', message.type);
    }
  }

  private startHeartbeat(): void {
    this.stopHeartbeat();
    
    this.heartbeatTimer = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.send({ type: 'ping' });
      }
    }, this.config.heartbeatInterval);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.config.maxReconnectAttempts!) {
      console.error('Max reconnection attempts reached');
      this.emit('max_reconnect_exceeded');
      return;
    }

    this.reconnectAttempts++;
    const delay = this.config.reconnectInterval! * Math.min(this.reconnectAttempts, 5);
    
    console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
    
    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, delay);
  }

  private cleanup(): void {
    this.stopHeartbeat();
    
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  private flushMessageQueue(): void {
    while (this.messageQueue.length > 0) {
      const message = this.messageQueue.shift();
      if (message) {
        this.send(message);
      }
    }
  }

  private restoreSubscriptions(): void {
    this.subscriptions.forEach((subscription) => {
      const [channel, entityId] = subscription.split(':');
      this.send({
        type: 'subscribe',
        channel,
        entity_id: entityId,
      });
    });
  }

  /**
   * Get connection state
   */
  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  /**
   * Get current WebSocket state
   */
  get readyState(): number {
    return this.ws?.readyState ?? WebSocket.CLOSED;
  }
}

// Singleton instance
let wsClient: WebSocketClient | null = null;

/**
 * Initialize WebSocket client
 */
export function initializeWebSocket(config: WebSocketConfig): WebSocketClient {
  if (wsClient) {
    wsClient.disconnect();
  }
  
  wsClient = new WebSocketClient(config);
  wsClient.connect();
  
  return wsClient;
}

/**
 * Get WebSocket client instance
 */
export function getWebSocketClient(): WebSocketClient | null {
  return wsClient;
}

/**
 * React Hook for WebSocket
 */
export function useWebSocket(): WebSocketClient | null {
  // This would be implemented with React context
  // For now, return the singleton
  return wsClient;
}