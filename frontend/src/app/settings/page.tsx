'use client'

import { useState, useEffect } from 'react'
import { 
  User, 
  Bell, 
  Shield, 
  CreditCard, 
  Users, 
  Key,
  Camera,
  Save,
  Check,
  X,
  Plus,
  Trash2,
  RefreshCw,
  AlertCircle,
  Settings as SettingsIcon,
  Globe,
  Link,
  ExternalLink
} from 'lucide-react'
import { api, type UserSettings } from '@/lib/api'
import { useToast } from '@/components/ui/toast-provider'
import { LuxuryCard } from '@/components/ui/luxury-card'
import { GoldenButton } from '@/components/ui/golden-button'
import { FormSkeleton } from '@/components/ui/loading-skeleton'

interface SettingsSection {
  id: string
  label: string
  icon: React.ReactNode
}

const settingsSections: SettingsSection[] = [
  { id: 'profile', label: 'Profile', icon: <User className="w-5 h-5" /> },
  { id: 'account', label: 'Account', icon: <Shield className="w-5 h-5" /> },
  { id: 'notifications', label: 'Notifications', icon: <Bell className="w-5 h-5" /> },
  { id: 'integrations', label: 'Integrations', icon: <Link className="w-5 h-5" /> },
  { id: 'billing', label: 'Billing', icon: <CreditCard className="w-5 h-5" /> },
  { id: 'team', label: 'Team', icon: <Users className="w-5 h-5" /> }
]

export default function SettingsPage() {
  const [settings, setSettings] = useState<UserSettings | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [activeSection, setActiveSection] = useState('profile')
  const [tempSettings, setTempSettings] = useState<UserSettings | null>(null)
  const { success, error } = useToast()

  const loadSettings = async () => {
    try {
      setLoading(true)
      const response = await api.getUserSettings()
      
      if (response.success && response.data) {
        setSettings(response.data)
        setTempSettings(response.data)
      } else {
        throw new Error(response.error || 'Failed to load settings')
      }
    } catch (err) {
      console.error('Settings load error:', err)
      error("Failed to load settings", err instanceof Error ? err.message : "Please try again")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSettings()
  }, [])

  const handleSaveSettings = async () => {
    if (!tempSettings) return

    try {
      setSaving(true)
      const response = await api.updateUserSettings(tempSettings)
      
      if (response.success && response.data) {
        setSettings(response.data)
        setTempSettings(response.data)
        success("Settings saved", "Your settings have been updated successfully")
      } else {
        throw new Error(response.error || 'Failed to save settings')
      }
    } catch (err) {
      error("Failed to save settings", err instanceof Error ? err.message : "Please try again")
    } finally {
      setSaving(false)
    }
  }

  const handleCancel = () => {
    setTempSettings(settings)
    success("Changes discarded", "Your changes have been discarded")
  }

  const hasChanges = JSON.stringify(settings) !== JSON.stringify(tempSettings)

  if (loading) {
    return (
      <div className="min-h-screen pt-20 md:pt-0 md:ml-64 p-6">
        <div className="max-w-7xl mx-auto">
          <FormSkeleton />
        </div>
      </div>
    )
  }

  if (!settings || !tempSettings) {
    return (
      <div className="min-h-screen pt-20 md:pt-0 md:ml-64 p-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-center py-12">
            <AlertCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-900 dark:text-gray-100 mb-2">
              Settings Unavailable
            </h3>
            <p className="text-gray-600 dark:text-gray-400 mb-6">
              We couldn't load your settings. Please try refreshing the page.
            </p>
            <GoldenButton 
              variant="luxury" 
              icon={RefreshCw} 
              iconPosition="left"
              onClick={loadSettings}
            >
              Retry
            </GoldenButton>
          </div>
        </div>
      </div>
    )
  }

  const renderProfileSection = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-4">
          Profile Information
        </h3>
        <div className="space-y-4">
          <div className="flex items-center space-x-6">
            <div className="relative">
              <div className="w-24 h-24 bg-gradient-to-br from-blue-500 to-purple-500 rounded-full flex items-center justify-center text-white text-2xl font-bold">
                {tempSettings.profile.name.split(' ').map(n => n[0]).join('').toUpperCase()}
              </div>
              <button
                className="absolute bottom-0 right-0 p-2 bg-white dark:bg-gray-800 rounded-full shadow-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
                onClick={() => success("Photo Upload", "Photo upload coming soon!")}
              >
                <Camera className="w-4 h-4" />
              </button>
            </div>
            <div className="flex-1">
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
                Upload a new profile photo
              </p>
              <GoldenButton
                variant="luxury"
                size="sm"
                icon={Camera}
                iconPosition="left"
                onClick={() => success("Photo Upload", "Photo upload coming soon!")}
              >
                Upload Photo
              </GoldenButton>
            </div>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Full Name
              </label>
              <input
                type="text"
                value={tempSettings.profile.name}
                onChange={(e) => setTempSettings({
                  ...tempSettings,
                  profile: { ...tempSettings.profile, name: e.target.value }
                })}
                className="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white dark:bg-gray-800"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Email Address
              </label>
              <input
                type="email"
                value={tempSettings.profile.email}
                onChange={(e) => setTempSettings({
                  ...tempSettings,
                  profile: { ...tempSettings.profile, email: e.target.value }
                })}
                className="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white dark:bg-gray-800"
              />
            </div>
            
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Company
              </label>
              <input
                type="text"
                value={tempSettings.profile.company}
                onChange={(e) => setTempSettings({
                  ...tempSettings,
                  profile: { ...tempSettings.profile, company: e.target.value }
                })}
                className="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white dark:bg-gray-800"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  )

  const renderNotificationsSection = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-4">
          Notification Preferences
        </h3>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-gray-900 dark:text-gray-100">Email Notifications</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">
                Receive email notifications for important updates
              </div>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={tempSettings.notifications.email}
                onChange={(e) => setTempSettings({
                  ...tempSettings,
                  notifications: { ...tempSettings.notifications, email: e.target.checked }
                })}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-gray-900 dark:text-gray-100">In-App Notifications</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">
                Show notifications within the application
              </div>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={tempSettings.notifications.inApp}
                onChange={(e) => setTempSettings({
                  ...tempSettings,
                  notifications: { ...tempSettings.notifications, inApp: e.target.checked }
                })}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-gray-900 dark:text-gray-100">Alert Notifications</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">
                Receive alerts for critical system events
              </div>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={tempSettings.notifications.alerts}
                onChange={(e) => setTempSettings({
                  ...tempSettings,
                  notifications: { ...tempSettings.notifications, alerts: e.target.checked }
                })}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
            </label>
          </div>
        </div>
      </div>
    </div>
  )

  const renderIntegrationsSection = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-4">
          Platform Integrations
        </h3>
        <div className="space-y-4">
          {tempSettings.integrations.map((integration) => (
            <div key={integration.id} className="flex items-center justify-between p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 bg-gray-100 dark:bg-gray-800 rounded-lg flex items-center justify-center">
                  <Globe className="w-5 h-5 text-gray-600 dark:text-gray-400" />
                </div>
                <div>
                  <div className="font-medium text-gray-900 dark:text-gray-100">
                    {integration.name}
                  </div>
                  {integration.connected && integration.lastSync && (
                    <div className="text-sm text-gray-500 dark:text-gray-400">
                      Last synced: {new Date(integration.lastSync).toLocaleDateString()}
                    </div>
                  )}
                </div>
              </div>
              
              <div className="flex items-center space-x-3">
                <div className={`flex items-center space-x-2 px-3 py-1 rounded-full text-sm font-medium ${
                  integration.connected 
                    ? 'bg-green-100 dark:bg-green-900/20 text-green-700 dark:text-green-400'
                    : 'bg-gray-100 dark:bg-gray-900/20 text-gray-700 dark:text-gray-400'
                }`}>
                  <div className={`w-2 h-2 rounded-full ${
                    integration.connected ? 'bg-green-500' : 'bg-gray-400'
                  }`} />
                  <span>{integration.connected ? 'Connected' : 'Disconnected'}</span>
                </div>
                
                <GoldenButton
                  variant="luxury"
                  size="sm"
                  icon={integration.connected ? X : Plus}
                  iconPosition="left"
                  onClick={() => success(
                    integration.connected ? "Disconnect" : "Connect", 
                    `${integration.name} integration ${integration.connected ? 'disconnected' : 'connected'}!`
                  )}
                >
                  {integration.connected ? 'Disconnect' : 'Connect'}
                </GoldenButton>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )

  const renderBillingSection = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-4">
          Billing & Subscription
        </h3>
        <div className="space-y-6">
          <LuxuryCard variant="floating" className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="text-xl font-bold text-gray-900 dark:text-gray-100 mb-2">
                  {tempSettings.billing.plan} Plan
                </h4>
                <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
                  Status: <span className={`font-medium ${
                    tempSettings.billing.status === 'active' 
                      ? 'text-green-600 dark:text-green-400' 
                      : 'text-red-600 dark:text-red-400'
                  }`}>
                    {tempSettings.billing.status.charAt(0).toUpperCase() + tempSettings.billing.status.slice(1)}
                  </span>
                </p>
                {tempSettings.billing.nextPayment && (
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Next payment: {new Date(tempSettings.billing.nextPayment).toLocaleDateString()}
                  </p>
                )}
              </div>
              <div className="text-right">
                <GoldenButton
                  variant="luxury"
                  icon={ExternalLink}
                  iconPosition="right"
                  onClick={() => success("Billing Portal", "Opening billing portal...")}
                >
                  Manage Billing
                </GoldenButton>
              </div>
            </div>
          </LuxuryCard>
        </div>
      </div>
    </div>
  )

  const renderSection = () => {
    switch (activeSection) {
      case 'profile':
        return renderProfileSection()
      case 'notifications':
        return renderNotificationsSection()
      case 'integrations':
        return renderIntegrationsSection()
      case 'billing':
        return renderBillingSection()
      case 'account':
        return (
          <div className="space-y-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
              Account Security
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Account security features coming soon!
            </p>
          </div>
        )
      case 'team':
        return (
          <div className="space-y-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
              Team Management
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Team management features coming soon!
            </p>
          </div>
        )
      default:
        return null
    }
  }

  return (
    <div className="min-h-screen pt-20 md:pt-0 md:ml-64 p-6">
      <div className="max-w-7xl mx-auto">
        
        {/* Header */}
        <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100">
              Settings
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Manage your account preferences and integrations
            </p>
          </div>
          
          {hasChanges && (
            <div className="flex items-center gap-3">
              <button
                onClick={handleCancel}
                disabled={saving}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors disabled:opacity-50"
              >
                <X className="w-4 h-4" />
                Cancel
              </button>
              
              <GoldenButton
                variant="luxury"
                icon={saving ? RefreshCw : Save}
                iconPosition="left"
                onClick={handleSaveSettings}
                disabled={saving}
                className={saving ? "animate-pulse" : ""}
              >
                {saving ? "Saving..." : "Save Changes"}
              </GoldenButton>
            </div>
          )}
        </div>

        {/* Settings Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
          
          {/* Sidebar */}
          <div className="lg:col-span-1">
            <LuxuryCard variant="floating" className="p-6">
              <nav className="space-y-2">
                {settingsSections.map((section) => (
                  <button
                    key={section.id}
                    onClick={() => setActiveSection(section.id)}
                    className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-left transition-colors ${
                      activeSection === section.id
                        ? 'bg-blue-100 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400'
                        : 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'
                    }`}
                  >
                    {section.icon}
                    <span className="font-medium">{section.label}</span>
                  </button>
                ))}
              </nav>
            </LuxuryCard>
          </div>

          {/* Main Content */}
          <div className="lg:col-span-3">
            <LuxuryCard variant="floating" className="p-8">
              {renderSection()}
            </LuxuryCard>
          </div>
        </div>

      </div>
    </div>
  )
}