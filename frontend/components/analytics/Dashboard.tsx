import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { DatePickerWithRange } from '@/components/ui/date-range-picker';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { ArrowUpIcon, ArrowDownIcon, TrendingUpIcon, DollarSignIcon, UsersIcon, TargetIcon, RefreshCwIcon } from 'lucide-react';
import { format } from 'date-fns';

// Mock data for demonstration
const mockMetrics = {
  totalSpend: 15750.00,
  totalRevenue: 67500.00,
  totalConversions: 1350,
  overallRoas: 4.29,
  averageCpa: 11.67,
  averageCtr: 2.15,
  changes: {
    spend: 12.5,
    revenue: 28.3,
    conversions: 22.7,
    roas: 14.2
  }
};

const platformData = [
  { name: 'Facebook', spend: 6000, revenue: 30000, roas: 5.0, color: '#1877F2' },
  { name: 'Google', spend: 5000, revenue: 22000, roas: 4.4, color: '#4285F4' },
  { name: 'TikTok', spend: 3000, revenue: 10500, roas: 3.5, color: '#000000' },
  { name: 'LinkedIn', spend: 1750, revenue: 5000, roas: 2.86, color: '#0077B5' }
];

const timeSeriesData = [
  { date: 'Jan 1', spend: 450, conversions: 45, roas: 4.2 },
  { date: 'Jan 2', spend: 520, conversions: 58, roas: 4.5 },
  { date: 'Jan 3', spend: 480, conversions: 52, roas: 4.3 },
  { date: 'Jan 4', spend: 550, conversions: 62, roas: 4.6 },
  { date: 'Jan 5', spend: 510, conversions: 55, roas: 4.4 },
  { date: 'Jan 6', spend: 530, conversions: 60, roas: 4.7 },
  { date: 'Jan 7', spend: 560, conversions: 65, roas: 4.8 }
];

const campaignScores = [
  { name: 'Summer Sale - Facebook', score: 92, status: 'healthy' },
  { name: 'Brand Keywords - Google', score: 88, status: 'healthy' },
  { name: 'Product Launch - TikTok', score: 75, status: 'healthy' },
  { name: 'B2B Leads - LinkedIn', score: 68, status: 'warning' },
  { name: 'Retargeting - Facebook', score: 45, status: 'critical' }
];

export function AnalyticsDashboard() {
  const [dateRange, setDateRange] = useState({ from: new Date(), to: new Date() });
  const [selectedMetric, setSelectedMetric] = useState('revenue');
  const [refreshing, setRefreshing] = useState(false);

  const handleRefresh = () => {
    setRefreshing(true);
    // Simulate API call
    setTimeout(() => setRefreshing(false), 1000);
  };

  const MetricCard = ({ title, value, change, icon: Icon, format = 'number' }) => {
    const isPositive = change > 0;
    const changeColor = isPositive ? 'text-green-600' : 'text-red-600';
    const ChangeIcon = isPositive ? ArrowUpIcon : ArrowDownIcon;

    const formatValue = (val) => {
      if (format === 'currency') return `$${val.toLocaleString()}`;
      if (format === 'percent') return `${val}%`;
      if (format === 'roas') return `${val}x`;
      return val.toLocaleString();
    };

    return (
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">{title}</CardTitle>
          <Icon className="h-4 w-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{formatValue(value)}</div>
          <div className={`flex items-center text-xs ${changeColor}`}>
            <ChangeIcon className="h-3 w-3 mr-1" />
            {Math.abs(change)}% from last period
          </div>
        </CardContent>
      </Card>
    );
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'healthy': return 'bg-green-500';
      case 'warning': return 'bg-yellow-500';
      case 'critical': return 'bg-red-500';
      default: return 'bg-gray-500';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Analytics Dashboard</h1>
          <p className="text-muted-foreground">Real-time performance metrics across all platforms</p>
        </div>
        <div className="flex gap-4">
          <DatePickerWithRange date={dateRange} setDate={setDateRange} />
          <Button onClick={handleRefresh} disabled={refreshing}>
            <RefreshCwIcon className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          title="Total Spend"
          value={mockMetrics.totalSpend}
          change={mockMetrics.changes.spend}
          icon={DollarSignIcon}
          format="currency"
        />
        <MetricCard
          title="Total Revenue"
          value={mockMetrics.totalRevenue}
          change={mockMetrics.changes.revenue}
          icon={TrendingUpIcon}
          format="currency"
        />
        <MetricCard
          title="Conversions"
          value={mockMetrics.totalConversions}
          change={mockMetrics.changes.conversions}
          icon={UsersIcon}
        />
        <MetricCard
          title="Overall ROAS"
          value={mockMetrics.overallRoas}
          change={mockMetrics.changes.roas}
          icon={TargetIcon}
          format="roas"
        />
      </div>

      {/* Main Charts */}
      <Tabs defaultValue="performance" className="space-y-4">
        <TabsList>
          <TabsTrigger value="performance">Performance Trends</TabsTrigger>
          <TabsTrigger value="platforms">Platform Comparison</TabsTrigger>
          <TabsTrigger value="campaigns">Campaign Scores</TabsTrigger>
        </TabsList>

        <TabsContent value="performance" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Performance Trends</CardTitle>
              <CardDescription>Daily metrics over selected period</CardDescription>
              <Select value={selectedMetric} onValueChange={setSelectedMetric}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="revenue">Revenue</SelectItem>
                  <SelectItem value="spend">Spend</SelectItem>
                  <SelectItem value="conversions">Conversions</SelectItem>
                  <SelectItem value="roas">ROAS</SelectItem>
                </SelectContent>
              </Select>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={350}>
                <LineChart data={timeSeriesData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey={selectedMetric}
                    stroke="#8884d8"
                    strokeWidth={2}
                    dot={{ fill: '#8884d8' }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="platforms" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Spend by Platform</CardTitle>
                <CardDescription>Budget allocation across platforms</CardDescription>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={platformData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="spend"
                    >
                      {platformData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>ROAS by Platform</CardTitle>
                <CardDescription>Return on ad spend comparison</CardDescription>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={platformData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="roas" fill="#82ca9d">
                      {platformData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="campaigns" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Campaign Performance Scores</CardTitle>
              <CardDescription>AI-powered campaign health assessment</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {campaignScores.map((campaign) => (
                  <div key={campaign.name} className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <div className={`w-3 h-3 rounded-full ${getStatusColor(campaign.status)}`} />
                      <div>
                        <p className="font-medium">{campaign.name}</p>
                        <p className="text-sm text-muted-foreground">Score: {campaign.score}/100</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      <div className="w-32 bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${getStatusColor(campaign.status)}`}
                          style={{ width: `${campaign.score}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium">{campaign.status}</span>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
          <CardDescription>Common analytics tasks</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4">
            <Button variant="outline">Generate Report</Button>
            <Button variant="outline">Export Data</Button>
            <Button variant="outline">Create Alert</Button>
            <Button variant="outline">Compare Periods</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}