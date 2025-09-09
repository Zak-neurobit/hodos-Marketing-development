"use client";

import { useState, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  LayoutGrid,
  TrendingUp,
  Users,
  Target,
  Settings,
  HelpCircle,
  Bell,
  Search,
  ChevronRight,
  Plus,
  Activity,
  DollarSign,
  Eye,
  MousePointer,
  ArrowUpRight,
  ArrowDownRight,
  MoreHorizontal,
  Calendar,
  Filter,
  Download,
  ChevronDown,
  Zap,
  Globe,
  Mail,
  Smartphone,
  Layers,
  BarChart3,
  PieChart,
  TrendingDown,
  RefreshCw,
  Clock,
  CheckCircle,
  AlertCircle,
  XCircle,
  User,
  LogOut,
  Command,
  Home,
  Briefcase,
  CreditCard,
  FileText,
  Shield,
  Lightbulb,
  Rocket,
  Award,
  Menu,
  X,
  Info,
  ArrowUp,
  ArrowDown,
  Minus,
  ChevronLeft,
  Hash,
  Database,
  Cpu,
  Send,
  Inbox,
  Archive,
  Star,
  Flag,
  Tag
} from "lucide-react";

export default function EnterpriseDashboard() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [selectedPeriod, setSelectedPeriod] = useState("30d");
  const [activeView, setActiveView] = useState("overview");
  const [searchQuery, setSearchQuery] = useState("");
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [commandMenuOpen, setCommandMenuOpen] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  useEffect(() => {
    // Check if a campaign was just created
    if (searchParams.get('campaign') === 'created') {
      setNotification('Campaign created successfully! It will start running within 30 minutes.');
      // Clear the URL parameter
      window.history.replaceState({}, '', '/dashboard');
      // Auto-hide notification after 5 seconds
      setTimeout(() => setNotification(null), 5000);
    }
  }, [searchParams]);

  // Premium color system matching Apple/Microsoft design
  const metrics = [
    {
      title: "Total Revenue",
      value: "$142,384",
      change: 12.5,
      trend: "up",
      icon: DollarSign,
      accentColor: "from-blue-500 to-blue-600",
      bgColor: "bg-blue-50/50",
      iconColor: "text-blue-600",
      sparkline: [40, 45, 38, 52, 48, 65, 72, 78],
      subtitle: "30 day revenue"
    },
    {
      title: "Active Campaigns", 
      value: "24",
      subValue: "3 launching today",
      change: 3,
      trend: "up",
      icon: Rocket,
      accentColor: "from-indigo-500 to-indigo-600",
      bgColor: "bg-indigo-50/50",
      iconColor: "text-indigo-600",
      sparkline: [20, 22, 19, 24, 23, 24, 24, 24],
      subtitle: "Currently running"
    },
    {
      title: "Conversion Rate",
      value: "3.24%",
      change: 0.48,
      trend: "up",
      icon: Target,
      accentColor: "from-emerald-500 to-emerald-600",
      bgColor: "bg-emerald-50/50",
      iconColor: "text-emerald-600",
      sparkline: [2.1, 2.3, 2.2, 2.8, 2.9, 3.0, 3.1, 3.24],
      subtitle: "All channels"
    },
    {
      title: "Customer Reach",
      value: "142.9K",
      change: -5.2,
      trend: "down",
      icon: Users,
      accentColor: "from-amber-500 to-amber-600",
      bgColor: "bg-amber-50/50",
      iconColor: "text-amber-600",
      sparkline: [380, 420, 390, 380, 360, 340, 350, 340],
      subtitle: "Unique visitors"
    }
  ];

  const campaigns = [
    {
      id: 1,
      name: "Summer Product Launch 2024",
      status: "active",
      priority: "high",
      budget: 15000,
      spent: 8421,
      performance: 68,
      roi: 3.2,
      channels: ["Email", "Social", "Search"],
      endDate: new Date("2024-08-15"),
      metrics: {
        impressions: "234K",
        clicks: "12.4K",
        conversions: "892"
      },
      health: "excellent",
      owner: "Sarah Johnson",
      avatar: "SJ"
    },
    {
      id: 2,
      name: "Back to School Campaign",
      status: "active",
      priority: "medium",
      budget: 12000,
      spent: 9200,
      performance: 45,
      roi: 2.1,
      channels: ["Social", "Display"],
      endDate: new Date("2024-09-01"),
      metrics: {
        impressions: "189K",
        clicks: "8.9K",
        conversions: "445"
      },
      health: "warning",
      owner: "Michael Chen",
      avatar: "MC"
    },
    {
      id: 3,
      name: "Enterprise Q4 Strategy",
      status: "scheduled",
      priority: "high",
      budget: 20000,
      spent: 0,
      performance: 0,
      roi: 0,
      channels: ["Email", "Search", "Video"],
      endDate: new Date("2024-10-01"),
      metrics: {
        impressions: "—",
        clicks: "—",
        conversions: "—"
      },
      health: "scheduled",
      owner: "Emily Davis",
      avatar: "ED"
    }
  ];

  const getStatusBadge = (status: string) => {
    const styles = {
      active: "bg-emerald-100 text-emerald-700 border-emerald-200",
      scheduled: "bg-slate-100 text-slate-700 border-slate-200",
      paused: "bg-amber-100 text-amber-700 border-amber-200",
      completed: "bg-blue-100 text-blue-700 border-blue-200"
    };
    return styles[status as keyof typeof styles] || styles.scheduled;
  };

  const getPriorityBadge = (priority: string) => {
    const styles = {
      high: "bg-red-50 text-red-600 border-red-200",
      medium: "bg-yellow-50 text-yellow-600 border-yellow-200",
      low: "bg-gray-50 text-gray-600 border-gray-200"
    };
    return styles[priority as keyof typeof styles] || styles.low;
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value);
  };

  const formatDate = (date: Date) => {
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    }).format(date);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-50/50">
      {/* Premium Sidebar - Microsoft Fluent inspired */}
      <aside className={`
        fixed left-0 top-0 bottom-0 z-40 flex flex-col
        bg-white/80 backdrop-blur-2xl border-r border-slate-200/50
        transition-all duration-300 ease-in-out shadow-xl
        ${sidebarCollapsed ? 'w-16' : 'w-64'}
      `}>
        {/* Logo Section */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-slate-200/50">
          <div className={`flex items-center gap-3 transition-opacity ${sidebarCollapsed ? 'opacity-0' : 'opacity-100'}`}>
            <div className="w-10 h-10 bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl flex items-center justify-center shadow-lg">
              <Command className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-base font-semibold text-slate-900">HODOS</h1>
              <p className="text-[10px] text-slate-500 uppercase tracking-widest">Marketing Suite</p>
            </div>
          </div>
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <Menu className="w-5 h-5 text-slate-600" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 overflow-y-auto">
          <div className="space-y-1">
            {[
              { icon: LayoutGrid, label: "Overview", id: "overview", href: "/dashboard", active: activeView === "overview" },
              { icon: Rocket, label: "Campaigns", id: "campaigns", href: "/campaigns", badge: "24", active: activeView === "campaigns" },
              { icon: Users, label: "Audience", id: "audience", href: "/audience", active: activeView === "audience" },
              { icon: BarChart3, label: "Analytics", id: "analytics", href: "/analytics", active: activeView === "analytics" },
              { icon: Zap, label: "Automation", id: "automation", href: "/automation", badge: "New", active: activeView === "automation" },
              { icon: FileText, label: "Reports", id: "reports", href: "/reports", active: activeView === "reports" },
              { icon: Database, label: "Data Studio", id: "data", href: "/data-studio", active: activeView === "data" },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Link key={item.id} href={item.href}>
                  <button
                    onClick={() => setActiveView(item.id)}
                    className={`
                    w-full flex items-center gap-3 px-3 py-2.5 rounded-lg
                    transition-all duration-200 group relative
                    ${item.active
                      ? "bg-slate-900 text-white shadow-lg"
                      : "hover:bg-slate-100 text-slate-700"
                    }
                    ${sidebarCollapsed ? 'justify-center' : ''}
                  `}
                >
                  <Icon className={`w-5 h-5 flex-shrink-0 ${item.active ? 'text-white' : 'text-slate-600'}`} />
                  {!sidebarCollapsed && (
                    <>
                      <span className="text-sm font-medium">{item.label}</span>
                      {item.badge && (
                        <span className={`
                          ml-auto px-2 py-0.5 text-[10px] rounded-full font-semibold
                          ${item.badge === "New" 
                            ? "bg-gradient-to-r from-blue-500 to-indigo-500 text-white"
                            : "bg-slate-200 text-slate-700"
                          }
                        `}>
                          {item.badge}
                        </span>
                      )}
                    </>
                  )}
                  {item.active && (
                    <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-gradient-to-b from-blue-400 to-indigo-600 rounded-r-full" />
                  )}
                  </button>
                </Link>
              );
            })}
          </div>

          {/* Secondary Navigation */}
          {!sidebarCollapsed && (
            <div className="mt-8">
              <p className="px-3 text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-2">
                Workspace
              </p>
              <div className="space-y-1">
                {[
                  { icon: Briefcase, label: "Projects" },
                  { icon: Tag, label: "Tags" },
                  { icon: Archive, label: "Archive" },
                ].map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.label}
                      className="w-full flex items-center gap-3 px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
                    >
                      <Icon className="w-4 h-4 text-slate-500" />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </nav>

        {/* User Section */}
        {!sidebarCollapsed && (
          <div className="p-4 border-t border-slate-200/50">
            <button className="w-full flex items-center gap-3 px-3 py-2 hover:bg-slate-100 rounded-lg transition-colors">
              <div className="w-8 h-8 bg-gradient-to-br from-violet-500 to-purple-600 rounded-lg flex items-center justify-center">
                <span className="text-white text-xs font-semibold">WV</span>
              </div>
              <div className="flex-1 text-left">
                <p className="text-sm font-medium text-slate-900">William V.</p>
                <p className="text-xs text-slate-500">Pro Account</p>
              </div>
              <Settings className="w-4 h-4 text-slate-400" />
            </button>
          </div>
        )}
      </aside>

      {/* Main Content Area */}
      <div className={`transition-all duration-300 ${sidebarCollapsed ? 'ml-16' : 'ml-64'}`}>
        {/* Top Navigation Bar - Apple-inspired */}
        <header className="sticky top-0 z-30 bg-white/70 backdrop-blur-xl border-b border-slate-200/50">
          <div className="flex items-center justify-between h-16 px-6">
            {/* Search with Command Palette */}
            <div className="flex items-center gap-4 flex-1">
              <div className="relative max-w-md w-full">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search or type a command..."
                  className="w-full pl-10 pr-24 py-2 bg-slate-50/50 border border-slate-200 rounded-lg text-sm 
                           focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
                      e.preventDefault();
                      setCommandMenuOpen(true);
                    }
                  }}
                />
                <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1">
                  <kbd className="px-1.5 py-0.5 text-[10px] bg-white border border-slate-200 rounded font-mono text-slate-500">⌘K</kbd>
                </div>
              </div>
            </div>

            {/* Right Section */}
            <div className="flex items-center gap-2">
              {/* Time Period Selector */}
              <div className="flex items-center bg-slate-50 rounded-lg p-1 border border-slate-200">
                {["24h", "7d", "30d", "90d"].map((period) => (
                  <button
                    key={period}
                    onClick={() => setSelectedPeriod(period)}
                    className={`
                      px-3 py-1.5 rounded-md text-xs font-medium transition-all
                      ${selectedPeriod === period
                        ? "bg-slate-900 text-white shadow-sm"
                        : "text-slate-600 hover:text-slate-900"
                      }
                    `}
                  >
                    {period}
                  </button>
                ))}
              </div>

              {/* Action Buttons */}
              <button className="p-2 text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
                <RefreshCw className="w-4 h-4" />
              </button>
              
              <button className="p-2 text-slate-600 hover:bg-slate-100 rounded-lg transition-colors relative">
                <Bell className="w-4 h-4" />
                <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-red-500 rounded-full ring-2 ring-white"></span>
              </button>

              <button className="p-2 text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
                <HelpCircle className="w-4 h-4" />
              </button>

              <div className="w-px h-8 bg-slate-200 mx-2" />

              {/* Primary CTA */}
              <Link href="/campaigns/create">
                <button className="flex items-center gap-2 px-4 py-2 bg-slate-900 text-white rounded-lg hover:bg-slate-800 transition-colors text-sm font-medium shadow-lg">
                  <Plus className="w-4 h-4" />
                  New Campaign
                </button>
              </Link>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="p-6">
          {/* Success Notification */}
          {notification && (
            <div className="mb-6 p-4 bg-emerald-50 border border-emerald-200 rounded-xl flex items-start gap-3 animate-in slide-in-from-top-5 duration-300">
              <CheckCircle className="w-5 h-5 text-emerald-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-sm font-medium text-emerald-900">{notification}</p>
              </div>
              <button
                onClick={() => setNotification(null)}
                className="p-1 hover:bg-emerald-100 rounded-lg transition-colors"
              >
                <X className="w-4 h-4 text-emerald-600" />
              </button>
            </div>
          )}

          {/* Page Header */}
          <div className="mb-8">
            <div className="flex items-center gap-2 text-sm text-slate-500 mb-2">
              <Home className="w-4 h-4" />
              <ChevronRight className="w-3 h-3" />
              <span>Dashboard</span>
              <ChevronRight className="w-3 h-3" />
              <span className="text-slate-900">Overview</span>
            </div>
            <h1 className="text-3xl font-bold text-slate-900">Marketing Command Center</h1>
            <p className="text-slate-600 mt-1">Real-time insights and campaign performance</p>
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            {metrics.map((metric) => {
              const Icon = metric.icon;
              return (
                <div key={metric.title} className="group relative bg-white rounded-2xl border border-slate-200/50 p-6 hover:shadow-2xl hover:border-slate-300 transition-all duration-300 overflow-hidden">
                  {/* Gradient accent line */}
                  <div className={`absolute top-0 left-0 right-0 h-1 bg-gradient-to-r ${metric.accentColor}`} />
                  
                  <div className="flex items-start justify-between mb-4">
                    <div className={`p-3 rounded-xl ${metric.bgColor} group-hover:scale-110 transition-transform duration-300`}>
                      <Icon className={`w-5 h-5 ${metric.iconColor}`} />
                    </div>
                    <button className="p-1 opacity-0 group-hover:opacity-100 transition-opacity">
                      <MoreHorizontal className="w-4 h-4 text-slate-400" />
                    </button>
                  </div>

                  <div className="space-y-2">
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">{metric.title}</p>
                    <div className="flex items-baseline gap-2">
                      <p className="text-3xl font-bold text-slate-900">{metric.value}</p>
                      <div className={`
                        flex items-center gap-0.5 text-xs font-semibold px-2 py-0.5 rounded-full
                        ${metric.trend === "up" 
                          ? "bg-emerald-100 text-emerald-700" 
                          : "bg-red-100 text-red-700"
                        }
                      `}>
                        {metric.trend === "up" ? (
                          <ArrowUp className="w-3 h-3" />
                        ) : (
                          <ArrowDown className="w-3 h-3" />
                        )}
                        {Math.abs(metric.change)}%
                      </div>
                    </div>
                    <p className="text-xs text-slate-500">{metric.subtitle}</p>
                    {metric.subValue && (
                      <p className="text-xs font-medium text-slate-700">{metric.subValue}</p>
                    )}
                  </div>

                  {/* Sparkline */}
                  <div className="mt-4 pt-4 border-t border-slate-100">
                    <div className="flex items-end gap-1 h-12">
                      {metric.sparkline.map((value, i) => (
                        <div
                          key={i}
                          className={`
                            flex-1 bg-gradient-to-t ${metric.accentColor} opacity-20 rounded-t-sm
                            hover:opacity-40 transition-opacity cursor-pointer
                          `}
                          style={{ height: `${(value / Math.max(...metric.sparkline)) * 100}%` }}
                        />
                      ))}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Campaigns Table - Enterprise style */}
          <div className="bg-white rounded-2xl border border-slate-200/50 shadow-xl overflow-hidden">
            <div className="flex items-center justify-between p-6 border-b border-slate-100">
              <div>
                <h2 className="text-xl font-bold text-slate-900">Active Campaigns</h2>
                <p className="text-sm text-slate-500 mt-0.5">Monitor and manage your marketing initiatives</p>
              </div>
              <div className="flex items-center gap-2">
                <button className="flex items-center gap-2 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
                  <Filter className="w-4 h-4" />
                  Filter
                </button>
                <button className="flex items-center gap-2 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
                  <Download className="w-4 h-4" />
                  Export
                </button>
              </div>
            </div>

            {/* Table Header */}
            <div className="grid grid-cols-12 gap-4 px-6 py-3 bg-slate-50/50 border-b border-slate-100 text-xs font-semibold text-slate-500 uppercase tracking-wider">
              <div className="col-span-4">Campaign</div>
              <div className="col-span-2">Status</div>
              <div className="col-span-2">Budget</div>
              <div className="col-span-2">Performance</div>
              <div className="col-span-1">ROI</div>
              <div className="col-span-1 text-right">Actions</div>
            </div>

            {/* Table Body */}
            <div className="divide-y divide-slate-100">
              {campaigns.map((campaign) => (
                <div key={campaign.id} className="grid grid-cols-12 gap-4 px-6 py-4 hover:bg-slate-50/50 transition-colors group">
                  {/* Campaign Info */}
                  <div className="col-span-4 flex items-center gap-3">
                    <div className="w-10 h-10 bg-gradient-to-br from-slate-100 to-slate-200 rounded-xl flex items-center justify-center text-xs font-semibold text-slate-600">
                      {campaign.avatar}
                    </div>
                    <div>
                      <p className="font-semibold text-slate-900 group-hover:text-blue-600 transition-colors cursor-pointer">
                        {campaign.name}
                      </p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className={`
                          inline-flex px-1.5 py-0.5 text-[10px] font-semibold rounded border
                          ${getPriorityBadge(campaign.priority)}
                        `}>
                          {campaign.priority.toUpperCase()}
                        </span>
                        <span className="text-xs text-slate-500">
                          Ends {formatDate(campaign.endDate)}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Status */}
                  <div className="col-span-2 flex items-center">
                    <span className={`
                      inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-lg border
                      ${getStatusBadge(campaign.status)}
                    `}>
                      <span className={`
                        w-1.5 h-1.5 rounded-full
                        ${campaign.status === 'active' ? 'bg-emerald-500' : ''}
                        ${campaign.status === 'scheduled' ? 'bg-slate-400' : ''}
                        ${campaign.status === 'paused' ? 'bg-amber-500' : ''}
                      `} />
                      {campaign.status.charAt(0).toUpperCase() + campaign.status.slice(1)}
                    </span>
                  </div>

                  {/* Budget */}
                  <div className="col-span-2">
                    <p className="text-sm font-semibold text-slate-900">
                      {formatCurrency(campaign.spent)} / {formatCurrency(campaign.budget)}
                    </p>
                    <div className="mt-1 w-full bg-slate-100 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="h-full bg-gradient-to-r from-blue-500 to-indigo-500 rounded-full transition-all duration-500"
                        style={{ width: `${(campaign.spent / campaign.budget) * 100}%` }}
                      />
                    </div>
                  </div>

                  {/* Performance */}
                  <div className="col-span-2">
                    <div className="flex items-center gap-2">
                      <div className={`
                        w-8 h-8 rounded-lg flex items-center justify-center
                        ${campaign.performance >= 70 ? 'bg-emerald-100' : ''}
                        ${campaign.performance >= 40 && campaign.performance < 70 ? 'bg-amber-100' : ''}
                        ${campaign.performance < 40 && campaign.performance > 0 ? 'bg-red-100' : ''}
                        ${campaign.performance === 0 ? 'bg-slate-100' : ''}
                      `}>
                        <span className={`
                          text-xs font-bold
                          ${campaign.performance >= 70 ? 'text-emerald-700' : ''}
                          ${campaign.performance >= 40 && campaign.performance < 70 ? 'text-amber-700' : ''}
                          ${campaign.performance < 40 && campaign.performance > 0 ? 'text-red-700' : ''}
                          ${campaign.performance === 0 ? 'text-slate-400' : ''}
                        `}>
                          {campaign.performance > 0 ? `${campaign.performance}%` : '—'}
                        </span>
                      </div>
                      <div className="text-xs text-slate-500">
                        <p>{campaign.metrics.impressions} imp</p>
                        <p>{campaign.metrics.clicks} clicks</p>
                      </div>
                    </div>
                  </div>

                  {/* ROI */}
                  <div className="col-span-1 flex items-center">
                    <span className="text-sm font-bold text-slate-900">
                      {campaign.roi > 0 ? `${campaign.roi}x` : '—'}
                    </span>
                  </div>

                  {/* Actions */}
                  <div className="col-span-1 flex items-center justify-end gap-1">
                    <button className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors opacity-0 group-hover:opacity-100">
                      <Eye className="w-4 h-4" />
                    </button>
                    <button className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors opacity-0 group-hover:opacity-100">
                      <Settings className="w-4 h-4" />
                    </button>
                    <button className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
                      <MoreHorizontal className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Table Footer */}
            <div className="px-6 py-4 bg-slate-50/30 border-t border-slate-100 flex items-center justify-between">
              <p className="text-sm text-slate-600">
                Showing <span className="font-semibold">3</span> of <span className="font-semibold">24</span> campaigns
              </p>
              <div className="flex items-center gap-2">
                <button className="px-3 py-1.5 text-sm text-slate-600 hover:bg-white border border-slate-200 rounded-lg transition-colors">
                  Previous
                </button>
                <button className="px-3 py-1.5 text-sm text-white bg-slate-900 hover:bg-slate-800 rounded-lg transition-colors">
                  Next
                </button>
              </div>
            </div>
          </div>

          {/* Bottom Actions */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-8">
            {/* Quick Actions */}
            <div className="bg-white rounded-2xl border border-slate-200/50 p-6">
              <h3 className="text-lg font-bold text-slate-900 mb-4">Quick Actions</h3>
              <div className="space-y-2">
                <Link href="/campaigns/create" className="block">
                  <button className="w-full flex items-center gap-3 p-3 hover:bg-slate-50 rounded-xl transition-colors text-left group">
                    <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center group-hover:scale-110 transition-transform">
                      <Plus className="w-5 h-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-semibold text-slate-900">Create Campaign</p>
                      <p className="text-xs text-slate-500">Launch a new initiative</p>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
                  </button>
                </Link>
                
                <Link href="/audience/import" className="block">
                  <button className="w-full flex items-center gap-3 p-3 hover:bg-slate-50 rounded-xl transition-colors text-left group">
                    <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-purple-600 rounded-xl flex items-center justify-center group-hover:scale-110 transition-transform">
                      <Users className="w-5 h-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-semibold text-slate-900">Import Contacts</p>
                      <p className="text-xs text-slate-500">Add audience data</p>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
                  </button>
                </Link>

                <Link href="/reports/generate" className="block">
                  <button className="w-full flex items-center gap-3 p-3 hover:bg-slate-50 rounded-xl transition-colors text-left group">
                    <div className="w-10 h-10 bg-gradient-to-br from-emerald-500 to-emerald-600 rounded-xl flex items-center justify-center group-hover:scale-110 transition-transform">
                      <FileText className="w-5 h-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-semibold text-slate-900">Generate Report</p>
                      <p className="text-xs text-slate-500">Export insights</p>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
                  </button>
                </Link>
              </div>
            </div>

            {/* AI Insights */}
            <div className="bg-gradient-to-br from-slate-900 to-slate-800 rounded-2xl p-6 text-white relative overflow-hidden">
              <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/20 rounded-full blur-3xl" />
              <div className="relative">
                <div className="flex items-center gap-2 mb-4">
                  <div className="w-8 h-8 bg-white/20 backdrop-blur rounded-lg flex items-center justify-center">
                    <Lightbulb className="w-5 h-5" />
                  </div>
                  <h3 className="text-lg font-bold">AI Insights</h3>
                </div>
                <p className="text-sm text-slate-200 mb-4">
                  Your email campaigns are outperforming industry standards by 23%. Consider increasing budget allocation by 15% to maximize ROI.
                </p>
                <div className="flex items-center gap-2 mb-4">
                  <div className="flex -space-x-1">
                    <div className="w-2 h-2 bg-emerald-400 rounded-full" />
                    <div className="w-2 h-2 bg-blue-400 rounded-full" />
                    <div className="w-2 h-2 bg-indigo-400 rounded-full" />
                  </div>
                  <span className="text-xs text-slate-300">Based on 1.2M data points</span>
                </div>
                <button className="w-full py-2.5 bg-white/20 hover:bg-white/30 backdrop-blur rounded-xl text-sm font-semibold transition-colors">
                  View Recommendations
                </button>
              </div>
            </div>

            {/* Recent Activity */}
            <div className="bg-white rounded-2xl border border-slate-200/50 p-6">
              <h3 className="text-lg font-bold text-slate-900 mb-4">Recent Activity</h3>
              <div className="space-y-3">
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 bg-emerald-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <CheckCircle className="w-4 h-4 text-emerald-600" />
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-slate-900">Campaign launched</p>
                    <p className="text-xs text-slate-500">Summer Sale 2024 is now live</p>
                    <p className="text-xs text-slate-400 mt-1">2 hours ago</p>
                  </div>
                </div>
                
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <BarChart3 className="w-4 h-4 text-blue-600" />
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-slate-900">Report generated</p>
                    <p className="text-xs text-slate-500">Q2 Performance Analysis ready</p>
                    <p className="text-xs text-slate-400 mt-1">5 hours ago</p>
                  </div>
                </div>
                
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 bg-amber-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <AlertCircle className="w-4 h-4 text-amber-600" />
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-slate-900">Budget alert</p>
                    <p className="text-xs text-slate-500">Fall Campaign reaching limit</p>
                    <p className="text-xs text-slate-400 mt-1">Yesterday</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}