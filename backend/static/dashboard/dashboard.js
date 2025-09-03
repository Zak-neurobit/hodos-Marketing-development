/**
 * HODOS Marketing Dashboard JavaScript
 * Real-time analytics dashboard with WebSocket support
 */

class DashboardManager {
    constructor() {
        this.websocket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.charts = {};
        this.currentWorkspaceId = this.getWorkspaceId();
        this.currentTimePeriod = '7d';
        this.isConnected = false;
        
        // Initialize asynchronously
        setTimeout(() => this.init(), 0);
    }

    async init() {
        this.showLoading(true);
        this.setupEventListeners();
        await this.loadInitialData();
        this.connectWebSocket();
        this.showLoading(false);
        
        // Start periodic refresh for non-real-time data
        setInterval(() => {
            if (!this.isConnected) {
                this.refreshData();
            }
        }, 30000); // Refresh every 30 seconds if not connected
    }

    getWorkspaceId() {
        // Get workspace ID from URL parameters or local storage
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get('workspace_id') || localStorage.getItem('currentWorkspaceId') || 'demo-workspace';
    }

    setupEventListeners() {
        // Time period selector
        document.getElementById('timePeriod').addEventListener('change', (e) => {
            this.currentTimePeriod = e.target.value;
            this.refreshData();
        });

        // Refresh button
        document.getElementById('refreshBtn').addEventListener('click', () => {
            this.refreshData();
        });

        // Chart metric selectors
        document.getElementById('trendMetric')?.addEventListener('change', (e) => {
            this.updateTrendsChart(e.target.value);
        });

        document.getElementById('heatmapMetric')?.addEventListener('change', (e) => {
            this.updateHeatmap(e.target.value);
        });

        // Modal close
        document.getElementById('modalClose')?.addEventListener('click', () => {
            this.hideModal();
        });

        document.getElementById('campaignModal')?.addEventListener('click', (e) => {
            if (e.target.id === 'campaignModal') {
                this.hideModal();
            }
        });

        // Alert close
        document.getElementById('alertClose')?.addEventListener('click', () => {
            this.hideAlert();
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.hideModal();
            }
            if (e.key === 'r' && (e.ctrlKey || e.metaKey)) {
                e.preventDefault();
                this.refreshData();
            }
        });

        // Handle window resize
        window.addEventListener('resize', () => {
            Object.values(this.charts).forEach(chart => {
                if (chart && typeof chart.resize === 'function') {
                    chart.resize();
                }
            });
        });
    }

    async loadInitialData() {
        try {
            await Promise.all([
                this.loadOverviewData(),
                this.loadCampaignsData(),
                this.loadAlertsData(),
                this.loadHeatmapData(),
                this.loadFunnelData()
            ]);
        } catch (error) {
            console.error('Failed to load initial data:', error);
            this.showToast('Failed to load dashboard data', 'error');
        }
    }

    async loadOverviewData() {
        try {
            const response = await fetch(`/dashboard/overview?workspace_id=${this.currentWorkspaceId}&period=${this.currentTimePeriod}`, {
                headers: {
                    'Authorization': `Bearer ${this.getToken()}`
                }
            });

            if (!response.ok) throw new Error('Failed to load overview data');

            const data = await response.json();
            this.updateOverviewMetrics(data);
            this.updateTrendsChart('clicks');
        } catch (error) {
            console.error('Error loading overview data:', error);
        }
    }

    async loadCampaignsData() {
        try {
            // Simulate campaign data for demo
            const campaignsData = {
                campaigns: [
                    {
                        id: '1',
                        name: 'Google Ads - Brand Campaign',
                        platform: 'Google Ads',
                        status: 'active',
                        metrics: {
                            impressions: 25000,
                            clicks: 1250,
                            ctr: 5.0,
                            conversions: 62,
                            spend: 850.00,
                            roas: 4.2
                        }
                    },
                    {
                        id: '2',
                        name: 'Facebook - Lookalike Audience',
                        platform: 'Facebook',
                        status: 'active',
                        metrics: {
                            impressions: 18500,
                            clicks: 925,
                            ctr: 5.0,
                            conversions: 38,
                            spend: 620.00,
                            roas: 3.8
                        }
                    },
                    {
                        id: '3',
                        name: 'LinkedIn - B2B Targeting',
                        platform: 'LinkedIn',
                        status: 'paused',
                        metrics: {
                            impressions: 8200,
                            clicks: 410,
                            ctr: 5.0,
                            conversions: 22,
                            spend: 450.00,
                            roas: 3.5
                        }
                    }
                ]
            };
            
            this.updateCampaignsTable(campaignsData.campaigns);
        } catch (error) {
            console.error('Error loading campaigns data:', error);
        }
    }

    async loadAlertsData() {
        try {
            const response = await fetch(`/dashboard/alerts?workspace_id=${this.currentWorkspaceId}`, {
                headers: {
                    'Authorization': `Bearer ${this.getToken()}`
                }
            });

            if (!response.ok) throw new Error('Failed to load alerts');

            const data = await response.json();
            this.updateAlertsSection(data);
        } catch (error) {
            console.error('Error loading alerts:', error);
            // Show demo alerts
            this.updateAlertsSection({
                critical_alerts: [
                    {
                        title: 'Campaign Performance Drop',
                        message: 'Google Ads campaign CTR dropped 25% in the last 24 hours',
                        timestamp: new Date().toISOString(),
                        severity: 'critical'
                    }
                ],
                warnings: [
                    {
                        title: 'Budget Threshold Reached',
                        message: 'Facebook campaign has consumed 80% of daily budget',
                        timestamp: new Date().toISOString(),
                        severity: 'warning'
                    }
                ],
                performance_anomalies: [],
                system_notifications: []
            });
        }
    }

    async loadHeatmapData() {
        try {
            const response = await fetch(`/dashboard/heatmap?workspace_id=${this.currentWorkspaceId}&metric=clicks&period=7d`, {
                headers: {
                    'Authorization': `Bearer ${this.getToken()}`
                }
            });

            if (response.ok) {
                const data = await response.json();
                this.updateHeatmap('clicks', data);
            } else {
                // Generate demo heatmap data
                this.generateDemoHeatmap();
            }
        } catch (error) {
            console.error('Error loading heatmap:', error);
            this.generateDemoHeatmap();
        }
    }

    async loadFunnelData() {
        try {
            const response = await fetch(`/dashboard/funnel/demo-funnel?workspace_id=${this.currentWorkspaceId}&period=${this.currentTimePeriod}`, {
                headers: {
                    'Authorization': `Bearer ${this.getToken()}`
                }
            });

            if (response.ok) {
                const data = await response.json();
                this.updateFunnelChart(data);
            } else {
                // Generate demo funnel data
                const demoFunnel = {
                    stages: [
                        { name: 'Visitors', users: 10000, conversion_rate: 100, drop_off_rate: 0 },
                        { name: 'Page Views', users: 8500, conversion_rate: 85, drop_off_rate: 15 },
                        { name: 'Add to Cart', users: 1200, conversion_rate: 14.1, drop_off_rate: 85.9 },
                        { name: 'Checkout', users: 800, conversion_rate: 66.7, drop_off_rate: 33.3 },
                        { name: 'Purchase', users: 125, conversion_rate: 15.6, drop_off_rate: 84.4 }
                    ]
                };
                this.updateFunnelChart(demoFunnel);
            }
        } catch (error) {
            console.error('Error loading funnel data:', error);
        }
    }

    updateOverviewMetrics(data) {
        const elements = {
            totalCampaigns: data.total_campaigns,
            totalImpressions: this.formatNumber(data.total_impressions),
            totalClicks: this.formatNumber(data.total_clicks),
            totalConversions: this.formatNumber(data.total_conversions),
            totalSpend: this.formatCurrency(data.total_spend),
            averageRoas: data.average_roas?.toFixed(2) || '0.00'
        };

        // Update metric values
        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value;
                element.classList.add('animate-update');
                setTimeout(() => element.classList.remove('animate-update'), 500);
            }
        });

        // Update period comparisons
        if (data.period_comparison) {
            this.updateMetricChanges(data.period_comparison);
        }
    }

    updateMetricChanges(comparison) {
        const changes = {
            impressionsChange: comparison.impressions_change,
            clicksChange: comparison.clicks_change,
            conversionsChange: comparison.conversions_change,
            spendChange: comparison.spend_change,
            roasChange: comparison.revenue_change
        };

        Object.entries(changes).forEach(([id, change]) => {
            const element = document.getElementById(id);
            if (element && change !== undefined) {
                const isPositive = change > 0;
                const isNegative = change < 0;
                
                let arrow;
                if (isPositive) {
                    arrow = '↑';
                } else if (isNegative) {
                    arrow = '↓';
                } else {
                    arrow = '→';
                }
                
                let changeClass;
                if (isPositive) {
                    changeClass = 'positive';
                } else if (isNegative) {
                    changeClass = 'negative';
                } else {
                    changeClass = 'neutral';
                }
                
                element.textContent = `${arrow} ${Math.abs(change).toFixed(1)}%`;
                element.className = 'metric-change';
                element.classList.add(changeClass);
            }
        });
    }

    updateTrendsChart(metric) {
        const ctx = document.getElementById('trendsChart');
        if (!ctx) return;

        // Destroy existing chart
        if (this.charts.trends) {
            this.charts.trends.destroy();
        }

        // Generate demo trend data
        const data = this.generateTrendData(metric);

        this.charts.trends = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: metric.charAt(0).toUpperCase() + metric.slice(1),
                    data: data.values,
                    borderColor: '#2563eb',
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        backgroundColor: 'rgba(255, 255, 255, 0.9)',
                        titleColor: '#1f2937',
                        bodyColor: '#374151',
                        borderColor: '#e5e7eb',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        display: true,
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        display: true,
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        }
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                }
            }
        });
    }

    updateFunnelChart(data) {
        const ctx = document.getElementById('funnelChart');
        if (!ctx) return;

        if (this.charts.funnel) {
            this.charts.funnel.destroy();
        }

        const colors = ['#10b981', '#06b6d4', '#3b82f6', '#6366f1', '#8b5cf6'];
        
        this.charts.funnel = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.stages.map(stage => stage.name),
                datasets: [{
                    data: data.stages.map(stage => stage.users),
                    backgroundColor: colors,
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                const stage = data.stages[context.dataIndex];
                                return `${context.label}: ${this.formatNumber(stage.users)} (${stage.conversion_rate}%)`;
                            }
                        }
                    }
                }
            }
        });

        // Update funnel insights
        const insights = document.getElementById('funnelInsights');
        if (insights && data.stages.length > 1) {
            const biggestDropOff = data.stages.slice(1).reduce((max, stage) => 
                stage.drop_off_rate > max.drop_off_rate ? stage : max
            );
            
            insights.innerHTML = `
                <strong>Key Insight:</strong> Biggest drop-off occurs at the 
                <strong>${biggestDropOff.name}</strong> stage with ${biggestDropOff.drop_off_rate}% abandonment rate.
            `;
        }
    }

    generateDemoHeatmap() {
        const container = document.getElementById('heatmapContainer');
        if (!container) return;

        const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
        const hours = Array.from({length: 24}, (_, i) => `${i.toString().padStart(2, '0')}:00`);

        let html = `
            <div class="heatmap-header">
                <div class="heatmap-days">
                    ${days.map(day => `<div class="day-label">${day}</div>`).join('')}
                </div>
            </div>
            <div class="heatmap-body">
                <div class="heatmap-hours">
                    ${hours.map(hour => `<div class="hour-label">${hour}</div>`).join('')}
                </div>
                <div class="heatmap-grid">
        `;

        // Generate heatmap cells
        for (let hour = 0; hour < 24; hour++) {
            html += '<div class="heatmap-row">';
            for (let day = 0; day < 7; day++) {
                const intensity = this.getHeatmapIntensity(hour, day);
                const value = Math.floor(Math.random() * 1000) + intensity * 200;
                html += `
                    <div class="heatmap-cell" 
                         data-intensity="${intensity}" 
                         data-hour="${hour}" 
                         data-day="${day}"
                         title="${days[day]} ${hours[hour]}: ${value} clicks">
                    </div>
                `;
            }
            html += '</div>';
        }

        html += `
                </div>
            </div>
            <div class="heatmap-legend">
                <span>Less</span>
                <div class="legend-scale">
                    ${Array.from({length: 6}, (_, i) => 
                        `<div class="legend-cell" data-intensity="${i}"></div>`
                    ).join('')}
                </div>
                <span>More</span>
            </div>
        `;

        container.innerHTML = html;

        // Add hover effects
        container.querySelectorAll('.heatmap-cell').forEach(cell => {
            cell.addEventListener('click', () => {
                const hour = cell.dataset.hour;
                const day = cell.dataset.day;
                this.showToast(`${days[day]} ${hours[hour]} selected`, 'info');
            });
        });
    }

    getHeatmapIntensity(hour, day) {
        // Business hours (9-17) on weekdays have higher intensity
        if (day < 5 && hour >= 9 && hour <= 17) {
            return Math.floor(Math.random() * 2) + 4; // 4-5
        }
        // Evening hours
        if (hour >= 19 && hour <= 22) {
            return Math.floor(Math.random() * 2) + 2; // 2-3
        }
        // Night and early morning
        if (hour <= 6 || hour >= 23) {
            return Math.floor(Math.random() * 2); // 0-1
        }
        // Default
        return Math.floor(Math.random() * 3) + 1; // 1-3
    }

    updateCampaignsTable(campaigns) {
        const tbody = document.getElementById('campaignsTableBody');
        if (!tbody) return;

        tbody.innerHTML = campaigns.map(campaign => `
            <tr onclick="dashboard.showCampaignDetails('${campaign.id}')">
                <td>
                    <div class="campaign-name">${campaign.name}</div>
                </td>
                <td>
                    <span class="platform-badge ${campaign.platform.toLowerCase().replace(' ', '-')}">${campaign.platform}</span>
                </td>
                <td>
                    <span class="status-badge ${campaign.status}">${campaign.status}</span>
                </td>
                <td>${this.formatNumber(campaign.metrics.impressions)}</td>
                <td>${this.formatNumber(campaign.metrics.clicks)}</td>
                <td>${campaign.metrics.ctr.toFixed(2)}%</td>
                <td>${campaign.metrics.conversions}</td>
                <td>${this.formatCurrency(campaign.metrics.spend)}</td>
                <td>${campaign.metrics.roas.toFixed(2)}x</td>
                <td>
                    <button class="action-btn primary" onclick="event.stopPropagation(); dashboard.editCampaign('${campaign.id}')">Edit</button>
                    <button class="action-btn secondary" onclick="event.stopPropagation(); dashboard.pauseCampaign('${campaign.id}')">Pause</button>
                </td>
            </tr>
        `).join('');
    }

    updateAlertsSection(alertsData) {
        // Update alert counts
        document.getElementById('criticalAlerts').textContent = alertsData.critical_alerts?.length || 0;
        document.getElementById('warningAlerts').textContent = alertsData.warnings?.length || 0;
        document.getElementById('infoAlerts').textContent = alertsData.system_notifications?.length || 0;

        // Update alerts container
        const container = document.getElementById('alertsContainer');
        if (!container) return;

        const allAlerts = [
            ...(alertsData.critical_alerts || []).map(alert => ({...alert, type: 'critical'})),
            ...(alertsData.warnings || []).map(alert => ({...alert, type: 'warning'})),
            ...(alertsData.performance_anomalies || []).map(alert => ({...alert, type: 'warning'})),
            ...(alertsData.system_notifications || []).map(alert => ({...alert, type: 'info'}))
        ];

        if (allAlerts.length === 0) {
            container.innerHTML = '<div class="no-alerts">No active alerts</div>';
            return;
        }

        container.innerHTML = allAlerts.slice(0, 5).map(alert => `
            <div class="alert-item ${alert.type}">
                <div class="alert-header">
                    <div class="alert-title">${alert.title || alert.message}</div>
                    <div class="alert-time">${this.formatTime(alert.timestamp)}</div>
                </div>
                <div class="alert-description">${alert.message || alert.description || ''}</div>
            </div>
        `).join('');
    }

    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/dashboard/ws?workspace_id=${this.currentWorkspaceId}&token=${this.getToken()}`;

        try {
            this.websocket = new WebSocket(wsUrl);
            
            this.websocket.onopen = () => {
                console.log('WebSocket connected');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                this.updateConnectionStatus('online', 'Connected');
                this.showToast('Real-time updates enabled', 'success');
            };

            this.websocket.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleWebSocketMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            this.websocket.onclose = () => {
                console.log('WebSocket disconnected');
                this.isConnected = false;
                this.updateConnectionStatus('offline', 'Disconnected');
                this.scheduleReconnect();
            };

            this.websocket.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.updateConnectionStatus('offline', 'Connection Error');
            };

        } catch (error) {
            console.error('Failed to create WebSocket connection:', error);
            this.updateConnectionStatus('offline', 'Connection Failed');
        }
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'metrics_update':
                this.handleMetricsUpdate(data.data);
                break;
            case 'campaign_status':
                this.handleCampaignUpdate(data.data);
                break;
            case 'alert':
                this.handleAlert(data.data);
                break;
            case 'conversion_event':
                this.handleConversionEvent(data.data);
                break;
            case 'anomaly_detected':
                this.handleAnomaly(data.data);
                break;
            case 'heartbeat':
                // Acknowledge heartbeat
                break;
            default:
                console.log('Unknown WebSocket message type:', data.type);
        }
    }

    handleMetricsUpdate(data) {
        // Update relevant charts and metrics in real-time
        if (data.campaign_id && this.charts.trends) {
            // Update trends chart with new data point
            this.addTrendDataPoint(data);
        }
        
        // Show notification for significant changes
        if (data.metric_type && data.value) {
            this.showToast(`${data.metric_type} updated: ${this.formatNumber(data.value)}`, 'info');
        }
    }

    handleCampaignUpdate(data) {
        // Update campaign status in table
        this.refreshCampaignsData();
        this.showToast(`Campaign ${data.campaign_name} status changed to ${data.status}`, 'info');
    }

    handleAlert(data) {
        // Add alert to alerts section
        this.loadAlertsData();
        
        // Show prominent notification for critical alerts
        if (data.priority === 'critical') {
            this.showAlert(data.message, 'error');
        }
        
        this.showToast(data.message, data.priority === 'critical' ? 'error' : 'warning');
    }

    handleConversionEvent(data) {
        // Update conversion metrics
        this.showToast(`New conversion: ${this.formatCurrency(data.conversion_data.value || 0)}`, 'success');
        
        // Optionally update charts with new conversion data
        if (this.charts.funnel) {
            // Update funnel chart if needed
        }
    }

    handleAnomaly(data) {
        this.showAlert(`Anomaly detected: ${data.description}`, 'warning');
        this.showToast('Performance anomaly detected', 'warning');
    }

    scheduleReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts);
            setTimeout(() => {
                this.reconnectAttempts++;
                this.connectWebSocket();
            }, delay);
        } else {
            this.updateConnectionStatus('offline', 'Connection Failed');
            this.showToast('Unable to establish real-time connection', 'error');
        }
    }

    updateConnectionStatus(status, text) {
        const indicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');
        
        if (indicator && statusText) {
            indicator.className = `status-indicator ${status}`;
            statusText.textContent = text;
        }
    }

    // Utility Methods
    generateTrendData(metric) {
        let days;
        if (this.currentTimePeriod === '1d') {
            days = 24;
        } else if (this.currentTimePeriod === '7d') {
            days = 7;
        } else if (this.currentTimePeriod === '30d') {
            days = 30;
        } else {
            days = 90;
        }
        
        const labels = [];
        const values = [];
        
        const baseValue = {
            'impressions': 5000,
            'clicks': 250,
            'conversions': 12,
            'spend': 125
        }[metric] || 100;

        for (let i = 0; i < days; i++) {
            if (this.currentTimePeriod === '1d') {
                labels.push(`${i}:00`);
            } else {
                const date = new Date();
                date.setDate(date.getDate() - (days - 1 - i));
                labels.push(date.toLocaleDateString());
            }
            
            // Generate realistic trend data with some randomness
            const trend = 1 + (Math.sin(i / days * Math.PI * 2) * 0.3);
            const randomness = 1 + (Math.random() - 0.5) * 0.4;
            values.push(Math.round(baseValue * trend * randomness));
        }

        return { labels, values };
    }

    addTrendDataPoint(data) {
        if (!this.charts.trends) return;
        
        const chart = this.charts.trends;
        const now = new Date().toLocaleTimeString();
        
        chart.data.labels.push(now);
        chart.data.datasets[0].data.push(data.value);
        
        // Keep only last 20 data points for real-time view
        if (chart.data.labels.length > 20) {
            chart.data.labels.shift();
            chart.data.datasets[0].data.shift();
        }
        
        chart.update('none');
    }

    getToken() {
        return localStorage.getItem('auth_token') || 'demo-token';
    }

    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        }
        if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }

    formatCurrency(amount) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD'
        }).format(amount);
    }

    formatTime(timestamp) {
        return new Date(timestamp).toLocaleTimeString();
    }

    showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.style.display = show ? 'flex' : 'none';
        }
    }

    showToast(message, type = 'info') {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <div class="toast-content">
                <div class="toast-message">${message}</div>
                <button class="toast-close" onclick="this.parentElement.parentElement.remove()">&times;</button>
            </div>
        `;

        container.appendChild(toast);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, 5000);
    }

    showAlert(message, type = 'warning') {
        const alertBar = document.getElementById('alertBar');
        const alertMessage = document.getElementById('alertMessage');
        
        if (alertBar && alertMessage) {
            alertMessage.textContent = message;
            alertBar.className = `alert-bar ${type}`;
            alertBar.style.display = 'block';
        }
    }

    hideAlert() {
        const alertBar = document.getElementById('alertBar');
        if (alertBar) {
            alertBar.style.display = 'none';
        }
    }

    showCampaignDetails(campaignId) {
        const modal = document.getElementById('campaignModal');
        const modalBody = document.getElementById('modalBody');
        
        if (modal && modalBody) {
            modalBody.innerHTML = `
                <div class="campaign-details">
                    <h3>Campaign Details</h3>
                    <p>Loading campaign data for ID: ${campaignId}</p>
                    <div class="campaign-metrics">
                        <!-- Campaign metrics would be loaded here -->
                    </div>
                </div>
            `;
            modal.style.display = 'flex';
        }
    }

    hideModal() {
        const modal = document.getElementById('campaignModal');
        if (modal) {
            modal.style.display = 'none';
        }
    }

    editCampaign(campaignId) {
        this.showToast(`Editing campaign ${campaignId}`, 'info');
    }

    pauseCampaign(campaignId) {
        this.showToast(`Campaign ${campaignId} paused`, 'warning');
    }

    async refreshData() {
        this.showLoading(true);
        try {
            await this.loadInitialData();
            this.showToast('Dashboard data refreshed', 'success');
        } catch (error) {
            this.showToast('Failed to refresh data', 'error');
        } finally {
            this.showLoading(false);
        }
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new DashboardManager();
});

// Add CSS animation for metric updates
const style = document.createElement('style');
style.textContent = `
    .animate-update {
        animation: metricUpdate 0.5s ease-out;
    }
    
    @keyframes metricUpdate {
        0% { transform: scale(1); }
        50% { transform: scale(1.05); color: #2563eb; }
        100% { transform: scale(1); }
    }
    
    .heatmap-header {
        display: grid;
        grid-template-columns: 50px 1fr;
        margin-bottom: 0.5rem;
    }
    
    .heatmap-days {
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 2px;
        text-align: center;
        font-size: 0.75rem;
        color: var(--text-muted);
    }
    
    .heatmap-body {
        display: grid;
        grid-template-columns: 50px 1fr;
        gap: 0.5rem;
    }
    
    .heatmap-hours {
        display: flex;
        flex-direction: column;
        gap: 2px;
        font-size: 0.75rem;
        color: var(--text-muted);
    }
    
    .hour-label {
        height: 12px;
        display: flex;
        align-items: center;
    }
    
    .heatmap-grid {
        display: flex;
        flex-direction: column;
        gap: 2px;
    }
    
    .heatmap-row {
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 2px;
    }
    
    .heatmap-cell {
        height: 12px;
        border-radius: 2px;
        cursor: pointer;
        transition: var(--transition);
    }
    
    .heatmap-legend {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.5rem;
        margin-top: 1rem;
        font-size: 0.75rem;
        color: var(--text-muted);
    }
    
    .legend-scale {
        display: flex;
        gap: 2px;
    }
    
    .legend-cell {
        width: 12px;
        height: 12px;
        border-radius: 2px;
    }
    
    .platform-badge {
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
    
    .platform-badge.google-ads {
        background: #e3f2fd;
        color: #1565c0;
    }
    
    .platform-badge.facebook {
        background: #e8f5e8;
        color: #2e7d2e;
    }
    
    .platform-badge.linkedin {
        background: #e1f5fe;
        color: #0277bd;
    }
    
    .no-alerts {
        text-align: center;
        color: var(--text-muted);
        padding: 2rem;
        font-style: italic;
    }
    
    .toast {
        position: relative;
        overflow: hidden;
    }
    
    .toast-content {
        display: flex;
        justify-content: space-between;
        align-items: start;
        gap: 1rem;
    }
    
    .toast-close {
        background: none;
        border: none;
        font-size: 1.25rem;
        color: var(--text-muted);
        cursor: pointer;
        line-height: 1;
    }
`;
document.head.appendChild(style);