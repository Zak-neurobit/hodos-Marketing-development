# Real-Time Analytics Dashboard

## Overview

The HODOS Marketing platform provides a sophisticated real-time analytics dashboard that streams live marketing metrics, campaign performance data, and alerts through WebSocket connections.

## Architecture

### Components

1. **Backend Service** (`realtime_analytics_service.py`)
   - Metric tracking and aggregation
   - WebSocket broadcasting
   - Time-series data management
   - Alert generation

2. **WebSocket API** (`realtime_analytics.py`)
   - Real-time data streaming
   - Bi-directional communication
   - Authentication and authorization
   - Channel subscriptions

3. **REST API** (`realtime_dashboard.py`)
   - Dashboard initialization
   - Historical data queries
   - Metric configuration

4. **React Dashboard** (`RealTimeDashboard.tsx`)
   - Live metric visualization
   - Interactive charts
   - Alert notifications
   - Performance monitoring

## Features

### Real-Time Metrics

Track and visualize key performance indicators in real-time:

- **Impressions**: Ad views and reach
- **Clicks**: User engagement
- **Conversions**: Goal completions
- **Spend**: Budget consumption
- **CTR**: Click-through rate
- **CPC**: Cost per click
- **CPA**: Cost per acquisition
- **ROAS**: Return on ad spend

### Aggregation Intervals

Metrics are aggregated over multiple time intervals:

- **Second**: Ultra real-time monitoring
- **Minute**: Standard real-time view
- **5 Minutes**: Short-term trends
- **Hour**: Hourly performance
- **Day**: Daily summaries

### Live Features

1. **Streaming Updates**
   - Sub-second metric updates
   - Automatic reconnection
   - Buffered delivery

2. **Interactive Charts**
   - Line charts for trends
   - Area charts for volume
   - Bar charts for comparisons

3. **Campaign Rankings**
   - Real-time leaderboards
   - Performance sorting
   - Dynamic updates

4. **Alert System**
   - Performance anomalies
   - Budget warnings
   - Goal achievements

## WebSocket Protocol

### Connection

```javascript
const ws = new WebSocket('wss://api.hodos.com/ws/analytics/{workspace_id}?token={jwt_token}');
```

### Authentication

Include JWT token in connection query parameters or send auth message:

```json
{
  "type": "auth",
  "token": "your-jwt-token"
}
```

### Message Types

#### Client → Server

1. **Subscribe to Campaign**
```json
{
  "type": "subscribe_campaign",
  "campaign_id": "campaign-uuid"
}
```

2. **Request Metrics**
```json
{
  "type": "get_metrics",
  "metrics": ["impressions", "clicks", "conversions"],
  "interval": "MINUTE",
  "duration": 3600
}
```

3. **Set Update Interval**
```json
{
  "type": "set_interval",
  "interval": 1000
}
```

4. **Heartbeat**
```json
{
  "type": "ping"
}
```

#### Server → Client

1. **Dashboard Initialization**
```json
{
  "type": "dashboard_init",
  "data": {
    "workspace_id": "workspace-uuid",
    "summary": {
      "active_campaigns": 12,
      "total_spend_today": 5432.10,
      "total_conversions_today": 234,
      "average_roas": 4.2,
      "trend": 12.5
    },
    "campaigns": [...],
    "alerts": [...]
  }
}
```

2. **Metric Update**
```json
{
  "type": "metric_update",
  "data": {
    "workspace_id": "workspace-uuid",
    "campaign_id": "campaign-uuid",
    "metric": "impressions",
    "value": 1250,
    "timestamp": "2024-01-15T10:30:45Z"
  }
}
```

3. **Alert Notification**
```json
{
  "type": "alert",
  "data": {
    "id": "alert-uuid",
    "severity": "warning",
    "message": "Campaign CTR dropped below 2%",
    "timestamp": "2024-01-15T10:30:45Z"
  }
}
```

## REST API Endpoints

### Get Dashboard Data
```http
GET /api/realtime/dashboard/{workspace_id}
```

Response:
```json
{
  "workspace_id": "workspace-uuid",
  "summary": {...},
  "real_time": {...},
  "campaigns": [...],
  "trending": [...],
  "alerts": [...]
}
```

### Get Specific Metrics
```http
GET /api/realtime/metrics/{workspace_id}?metrics=impressions,clicks&interval=MINUTE&duration=3600
```

### Track Metric (Testing)
```http
POST /api/realtime/track
{
  "workspace_id": "workspace-uuid",
  "metric": "conversions",
  "value": 5,
  "campaign_id": "campaign-uuid"
}
```

### Get Trends
```http
GET /api/realtime/trends/{workspace_id}?metrics=conversions,ctr&period=hour
```

## React Integration

### Setup Component

```tsx
import RealTimeDashboard from './components/analytics/RealTimeDashboard';

function App() {
  return (
    <RealTimeDashboard workspaceId={workspaceId} />
  );
}
```

### Custom Hooks

```tsx
// useRealtimeMetrics.ts
export function useRealtimeMetrics(workspaceId: string) {
  const [metrics, setMetrics] = useState(null);
  const [connected, setConnected] = useState(false);
  
  useEffect(() => {
    const ws = new WebSocket(`${WS_URL}/ws/analytics/${workspaceId}`);
    
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === 'metric_update') {
        setMetrics(prev => updateMetrics(prev, message.data));
      }
    };
    
    return () => ws.close();
  }, [workspaceId]);
  
  return { metrics, connected };
}
```

## Performance Optimization

### Client-Side

1. **Data Buffering**
   - Batch updates every 100ms
   - Limit chart data points to 100
   - Use virtual scrolling for lists

2. **Rendering Optimization**
   - React.memo for chart components
   - Throttle chart updates
   - Use CSS transforms for animations

3. **Memory Management**
   - Clear old data periodically
   - Limit buffer sizes
   - Unsubscribe from unused channels

### Server-Side

1. **Metric Aggregation**
   - Pre-aggregate common queries
   - Use time-series optimized storage
   - Implement data retention policies

2. **WebSocket Optimization**
   - Channel-based broadcasting
   - Message compression
   - Connection pooling

3. **Caching Strategy**
   - Cache aggregated metrics
   - Short TTL for real-time data
   - Warm cache for popular dashboards

## Configuration

### Environment Variables

```bash
# WebSocket Configuration
WS_MAX_CONNECTIONS=10000
WS_PING_INTERVAL=30
WS_MESSAGE_SIZE_LIMIT=1048576

# Real-time Analytics
REALTIME_BUFFER_SIZE=1000
REALTIME_AGGREGATION_INTERVALS=SECOND,MINUTE,FIVE_MINUTES,HOUR
REALTIME_METRIC_RETENTION_DAYS=30

# Performance
REALTIME_BATCH_SIZE=100
REALTIME_WORKER_THREADS=4
```

### Redis Keys

```
# Real-time metrics
metrics:buffer:{workspace_id}:{metric_type}
metrics:aggregated:{workspace_id}:{metric}:{interval}

# WebSocket channels
ws:channel:analytics:{workspace_id}
ws:channel:campaign:{campaign_id}

# User subscriptions
ws:subscriptions:{user_id}
```

## Monitoring

### Metrics to Track

1. **WebSocket Health**
   - Active connections
   - Message throughput
   - Connection duration
   - Error rates

2. **Data Pipeline**
   - Metric ingestion rate
   - Aggregation latency
   - Buffer utilization
   - Broadcasting delays

3. **Client Performance**
   - Render times
   - Memory usage
   - WebSocket latency
   - Chart update frequency

### Alerts

Configure alerts for:

- WebSocket connection spikes
- High message latency (>500ms)
- Buffer overflow
- Aggregation failures
- Client disconnection rates

## Troubleshooting

### Common Issues

1. **Connection Drops**
   - Check authentication
   - Verify network stability
   - Monitor server resources
   - Review firewall rules

2. **Data Delays**
   - Check aggregation pipeline
   - Monitor Redis performance
   - Review buffer sizes
   - Verify time synchronization

3. **High Memory Usage**
   - Limit data retention
   - Reduce buffer sizes
   - Implement pagination
   - Clear old subscriptions

### Debug Mode

Enable debug logging:

```javascript
// Client
localStorage.setItem('DEBUG_REALTIME', 'true');

// Server
REALTIME_DEBUG=true
LOG_LEVEL=debug
```

## Security Considerations

1. **Authentication**
   - JWT token validation
   - Workspace access verification
   - Rate limiting per user

2. **Data Isolation**
   - Channel-based permissions
   - Workspace data segregation
   - Campaign access control

3. **Input Validation**
   - Metric type validation
   - Value range checking
   - Timestamp verification

## Best Practices

1. **Dashboard Design**
   - Show most important metrics first
   - Use appropriate chart types
   - Provide context with trends
   - Clear visual hierarchy

2. **Performance**
   - Implement virtual scrolling
   - Throttle updates appropriately
   - Use web workers for calculations
   - Optimize re-renders

3. **User Experience**
   - Show connection status
   - Provide manual refresh
   - Handle errors gracefully
   - Offer data export options

## Future Enhancements

1. **Advanced Analytics**
   - Predictive metrics
   - Anomaly detection
   - Custom metric formulas
   - Correlation analysis

2. **Collaboration**
   - Shared dashboards
   - Annotations
   - Real-time cursors
   - Chat integration

3. **Mobile Support**
   - Responsive charts
   - Touch interactions
   - Push notifications
   - Offline capability