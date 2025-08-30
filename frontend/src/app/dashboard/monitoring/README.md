# HODOS Marketing - Real-Time Monitoring Dashboard

## Overview

A beautiful Tesla/SpaceX-inspired real-time monitoring dashboard built with Next.js 14, TypeScript, and shadcn/ui components. This dashboard provides comprehensive monitoring of AI agents, system performance, and real-time alerts.

## Features

### 🤖 Agent Monitoring
- **Real-time agent status cards** showing current state (working, idle, error, offline)
- **Performance metrics** including CPU usage, memory consumption, tasks completed, and error rates
- **Interactive controls** to start, pause, restart, and configure agents
- **Current task display** showing what each agent is actively working on

### 📊 Performance Analytics
- **System health indicators** with CPU, memory, connections, and requests per second
- **Real-time line charts** showing system performance over time
- **Agent status distribution** pie chart showing the breakdown of agent states
- **Regional activity heat map** (placeholder for future implementation)

### 🚨 Alert System
- **Real-time notifications** with filtering and acknowledgment
- **Alert types**: info, warning, error, success
- **Timestamp tracking** and agent-specific alerts
- **Bulk operations** to clear all alerts

### 🎨 Design Features
- **Tesla/SpaceX inspired dark theme** with futuristic aesthetics
- **Glow effects** and animations for active elements
- **Grid patterns** and space-age visual elements
- **Responsive design** that works on all screen sizes
- **Custom scrollbars** with themed styling

## Technical Implementation

### WebSocket Connection
- Connects to `ws://localhost:8765` for real-time updates
- Automatic reconnection with exponential backoff
- Heartbeat mechanism to maintain connection
- Message queuing for offline scenarios

### Components Architecture
- **useMonitoringWebSocket hook** for real-time data management
- **Modular component design** with reusable cards and charts
- **Type-safe interfaces** for all data structures
- **Performance optimized** with React.memo and useCallback

### Styling
- **Custom CSS classes** for Tesla/SpaceX theme
- **CSS variables** for consistent theming
- **Tailwind CSS** for utility-first styling
- **Responsive breakpoints** for mobile and desktop

## Usage

### Access the Dashboard
Navigate to: `http://localhost:3002/dashboard/monitoring`

### WebSocket Backend
Ensure your backend WebSocket server is running on port 8765:
```bash
# Backend should expose WebSocket endpoint
ws://localhost:8765
```

### Agent Commands
The dashboard can send commands to agents:
- `start` - Start an idle agent
- `pause` - Pause a working agent  
- `restart` - Restart an agent
- Custom commands with parameters

## Data Structures

### Agent Status
```typescript
interface AgentStatus {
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
```

### System Metrics
```typescript
interface SystemMetrics {
  timestamp: string;
  cpu: number;
  memory: number;
  activeConnections: number;
  requestsPerSecond: number;
  responseTime: number;
}
```

### Alert Notifications
```typescript
interface AlertNotification {
  id: string;
  type: 'info' | 'warning' | 'error' | 'success';
  title: string;
  message: string;
  timestamp: string;
  agentId?: string;
  acknowledged: boolean;
}
```

## Development Mode Features

- **Mock data generation** for testing without backend
- **Debug panel** showing connection status and data counts
- **Real-time metric simulation** with 5-second intervals
- **Development warnings** and connection status indicators

## Customization

### Colors
Edit the `COLORS` constant in the component to customize the theme:
```typescript
const COLORS = {
  primary: '#00D4FF',    // Tesla blue
  secondary: '#FF6B35',  // SpaceX orange
  success: '#00FF88',    // Neon green
  warning: '#FFD700',    // Warning gold
  error: '#FF4757',      // Danger red
  // ... more colors
};
```

### Charts
The dashboard uses Recharts for data visualization. Customize charts by modifying the chart components in the `PerformanceCharts` function.

### Layout
Modify the grid layout and component arrangement by editing the JSX structure in the main return statement.

## Future Enhancements

- **Regional heat map** with geographic data visualization
- **Historical data persistence** and time-range selection
- **Advanced filtering** for alerts and metrics
- **Export functionality** for reports and data
- **Voice commands** integration
- **Mobile app** connectivity
- **3D visualizations** for complex data relationships

## File Structure

```
src/app/dashboard/monitoring/
├── page.tsx                     # Main dashboard component
├── README.md                    # This documentation
src/hooks/
├── useMonitoringWebSocket.ts    # WebSocket connection hook
src/lib/
├── websocket.ts                 # WebSocket client implementation
src/components/ui/
├── alert.tsx                    # Alert component
├── badge.tsx                    # Badge component
├── progress.tsx                 # Progress bar component
└── separator.tsx                # Separator component
```

## Performance Notes

- **Bundle size**: ~118 kB for the monitoring page
- **First load**: ~326 kB including shared chunks
- **Real-time updates**: 5-second intervals for system metrics
- **Data retention**: Last 100 metric points, 50 recent alerts
- **WebSocket**: Automatic reconnection with max 10 attempts

The dashboard is production-ready and provides a comprehensive monitoring solution for the HODOS Marketing Platform's AI agents and system performance.