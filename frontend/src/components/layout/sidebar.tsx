'use client'

import React, { useState, useEffect } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  BarChart3,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Gauge,
  MessageSquare,
  Settings,
  Target,
  Users,
  Zap,
  TrendingUp,
  PieChart,
  FileText,
  Megaphone,
  Brain,
  Shield,
  User,
  LogOut,
  Sparkles,
  Activity
} from 'lucide-react'

interface SidebarProps {
  className?: string
}

interface NavigationItem {
  title: string
  href: string
  icon: React.ComponentType<{ className?: string }>
  badge?: string | number
  submenu?: NavigationItem[]
}

const navigationItems: NavigationItem[] = [
  {
    title: 'Dashboard',
    href: '/dashboard',
    icon: Gauge,
    badge: '3'
  },
  {
    title: 'Campaigns',
    href: '/campaigns',
    icon: Target,
    badge: 'NEW',
    submenu: [
      { title: 'Active Campaigns', href: '/campaigns/active', icon: Activity },
      { title: 'Create Campaign', href: '/campaigns/create', icon: Sparkles },
      { title: 'Templates', href: '/campaigns/templates', icon: FileText }
    ]
  },
  {
    title: 'AI Agents',
    href: '/agents',
    icon: Brain,
    badge: '12'
  },
  {
    title: 'Analytics',
    href: '/analytics',
    icon: BarChart3,
    submenu: [
      { title: 'Performance', href: '/analytics/performance', icon: TrendingUp },
      { title: 'Reports', href: '/analytics/reports', icon: PieChart },
      { title: 'Insights', href: '/analytics/insights', icon: Zap }
    ]
  },
  {
    title: 'Marketing',
    href: '/marketing',
    icon: Megaphone,
    submenu: [
      { title: 'Content', href: '/marketing/content', icon: FileText },
      { title: 'Social Media', href: '/marketing/social', icon: MessageSquare },
      { title: 'Email Campaigns', href: '/marketing/email', icon: Briefcase }
    ]
  },
  {
    title: 'Team',
    href: '/team',
    icon: Users
  },
  {
    title: 'Settings',
    href: '/settings',
    icon: Settings
  }
]

export function Sidebar({ className }: SidebarProps) {
  const [isCollapsed, setIsCollapsed] = useState(false)
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set())
  const pathname = usePathname()

  // Persist sidebar state
  useEffect(() => {
    const saved = localStorage.getItem('sidebar-collapsed')
    if (saved) {
      setIsCollapsed(JSON.parse(saved))
    }
  }, [])

  const toggleSidebar = () => {
    const newState = !isCollapsed
    setIsCollapsed(newState)
    localStorage.setItem('sidebar-collapsed', JSON.stringify(newState))
  }

  const toggleSubmenu = (href: string) => {
    const newExpanded = new Set(expandedItems)
    if (newExpanded.has(href)) {
      newExpanded.delete(href)
    } else {
      newExpanded.add(href)
    }
    setExpandedItems(newExpanded)
  }

  const isActiveRoute = (href: string) => {
    return pathname === href || pathname.startsWith(href + '/')
  }

  return (
    <div
      className={cn(
        'relative flex flex-col bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700 transition-all duration-300 ease-in-out',
        isCollapsed ? 'w-16' : 'w-64',
        className
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200 dark:border-gray-700">
        {!isCollapsed && (
          <div className="flex items-center space-x-2 animate-fade-in">
            <div className="w-8 h-8 bg-gradient-to-br from-lapis-500 to-lapis-600 rounded-lg flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div className="font-display">
              <h1 className="text-lg font-bold text-lapis-500 dark:text-white">HODOS</h1>
              <p className="text-xs text-gray-500 dark:text-gray-400 -mt-1">AI Marketing</p>
            </div>
          </div>
        )}
        
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={toggleSidebar}
          className="ml-auto"
        >
          {isCollapsed ? (
            <ChevronRight className="w-4 h-4" />
          ) : (
            <ChevronLeft className="w-4 h-4" />
          )}
        </Button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-2 py-4 space-y-1 overflow-y-auto luxury-scroll">
        {navigationItems.map((item) => (
          <div key={item.href}>
            {/* Main navigation item */}
            <div
              className={cn(
                'group flex items-center justify-between rounded-lg transition-all duration-200',
                isActiveRoute(item.href)
                  ? 'bg-lapis-50 dark:bg-lapis-950/20 text-lapis-600 dark:text-lapis-400'
                  : 'text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800'
              )}
            >
              <Link
                href={item.href}
                className={cn(
                  'flex items-center flex-1 px-3 py-2 text-sm font-medium rounded-lg transition-all duration-200',
                  isCollapsed && 'justify-center',
                  isActiveRoute(item.href)
                    ? 'text-lapis-600 dark:text-lapis-400 bg-lapis-50 dark:bg-lapis-950/20'
                    : 'hover:text-gray-900 dark:hover:text-white'
                )}
              >
                <item.icon className={cn('flex-shrink-0 w-5 h-5', !isCollapsed && 'mr-3')} />
                
                {!isCollapsed && (
                  <>
                    <span className="truncate">{item.title}</span>
                    {item.badge && (
                      <span className={cn(
                        'ml-auto px-2 py-1 text-xs font-semibold rounded-full',
                        typeof item.badge === 'number' || item.badge === 'NEW'
                          ? 'bg-gold-500 text-white'
                          : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
                      )}>
                        {item.badge}
                      </span>
                    )}
                  </>
                )}
              </Link>

              {/* Submenu toggle */}
              {item.submenu && !isCollapsed && (
                <Button
                  variant="ghost"
                  size="icon-sm"
                  onClick={() => toggleSubmenu(item.href)}
                  className="mr-2"
                >
                  <ChevronRight
                    className={cn(
                      'w-4 h-4 transition-transform duration-200',
                      expandedItems.has(item.href) && 'rotate-90'
                    )}
                  />
                </Button>
              )}
            </div>

            {/* Submenu */}
            {item.submenu && !isCollapsed && (
              <div
                className={cn(
                  'overflow-hidden transition-all duration-300 ease-in-out',
                  expandedItems.has(item.href)
                    ? 'max-h-96 opacity-100 mt-1'
                    : 'max-h-0 opacity-0'
                )}
              >
                <div className="ml-4 space-y-1 border-l border-gray-200 dark:border-gray-700 pl-4">
                  {item.submenu.map((subItem) => (
                    <Link
                      key={subItem.href}
                      href={subItem.href}
                      className={cn(
                        'flex items-center px-3 py-2 text-sm rounded-lg transition-all duration-200',
                        isActiveRoute(subItem.href)
                          ? 'bg-lapis-50 dark:bg-lapis-950/20 text-lapis-600 dark:text-lapis-400 font-medium'
                          : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white hover:bg-gray-50 dark:hover:bg-gray-800'
                      )}
                    >
                      <subItem.icon className="w-4 h-4 mr-3 flex-shrink-0" />
                      <span className="truncate">{subItem.title}</span>
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-gray-200 dark:border-gray-700">
        {!isCollapsed ? (
          <div className="space-y-2 animate-fade-in">
            {/* User profile */}
            <div className="flex items-center p-2 rounded-lg bg-gray-50 dark:bg-gray-800">
              <div className="w-8 h-8 bg-gradient-to-br from-gold-500 to-gold-600 rounded-full flex items-center justify-center">
                <User className="w-4 h-4 text-white" />
              </div>
              <div className="ml-3 flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                  John Doe
                </p>
                <p className="text-xs text-gray-500 dark:text-gray-400 truncate">
                  Admin
                </p>
              </div>
            </div>

            {/* Quick actions */}
            <div className="flex space-x-2">
              <Button variant="ghost" size="sm" className="flex-1">
                <Shield className="w-4 h-4 mr-2" />
                Security
              </Button>
              <Button variant="ghost" size="sm" className="flex-1">
                <LogOut className="w-4 h-4 mr-2" />
                Logout
              </Button>
            </div>

            {/* Status indicator */}
            <div className="flex items-center justify-center p-2 text-xs text-gray-500 dark:text-gray-400">
              <div className="w-2 h-2 bg-green-500 rounded-full mr-2 animate-pulse" />
              All systems operational
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-2">
            <Button variant="ghost" size="icon-sm">
              <User className="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="icon-sm">
              <LogOut className="w-4 h-4" />
            </Button>
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
          </div>
        )}
      </div>

      {/* Resize handle (optional) */}
      <div className="absolute top-0 right-0 w-1 h-full bg-transparent hover:bg-lapis-500/20 cursor-col-resize transition-colors duration-200" />
    </div>
  )
}