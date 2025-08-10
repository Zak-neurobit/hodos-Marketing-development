import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { 
  Building2Icon, 
  BarChart3Icon, 
  SettingsIcon, 
  UsersIcon,
  FileTextIcon,
  PaletteIcon,
  GlobeIcon,
  ShieldCheckIcon
} from 'lucide-react';

interface ClientPortalProps {
  clientId: string;
}

export function ClientPortal({ clientId }: ClientPortalProps) {
  const [portalData, setPortalData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // In production, fetch actual portal data
    setPortalData({
      client: {
        company_name: "Acme Corporation",
        logo_url: null,
        primary_color: "#1a73e8",
        allowed_platforms: ["facebook", "google", "tiktok"]
      },
      agency: {
        name: "Digital Marketing Pro",
        logo_url: "/agency-logo.png",
        support_email: "support@digitalmarketingpro.com"
      },
      user: {
        role: "admin",
        can_view_analytics: true,
        can_manage_campaigns: true,
        can_manage_budget: false
      }
    });
    setLoading(false);
  }, [clientId]);

  if (loading) return <div>Loading...</div>;

  const { client, agency, user } = portalData;

  // Apply custom branding
  useEffect(() => {
    if (client.primary_color) {
      document.documentElement.style.setProperty('--primary-color', client.primary_color);
    }
  }, [client.primary_color]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="container mx-auto px-4 py-4 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            {client.logo_url ? (
              <img src={client.logo_url} alt={client.company_name} className="h-8" />
            ) : (
              <h1 className="text-xl font-bold">{client.company_name}</h1>
            )}
          </div>
          <div className="flex items-center space-x-4 text-sm text-gray-600">
            <span>Powered by {agency.name}</span>
            <Button variant="ghost" size="sm">Support</Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {/* Welcome Section */}
        <div className="mb-8">
          <h2 className="text-2xl font-bold mb-2">Welcome to Your Marketing Dashboard</h2>
          <p className="text-gray-600">
            View your campaign performance and manage your marketing activities
          </p>
        </div>

        {/* Permission Alert */}
        {!user.can_manage_campaigns && (
          <Alert className="mb-6">
            <ShieldCheckIcon className="h-4 w-4" />
            <AlertDescription>
              You have view-only access. Contact your account administrator to request additional permissions.
            </AlertDescription>
          </Alert>
        )}

        {/* Main Tabs */}
        <Tabs defaultValue="overview" className="space-y-4">
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            {user.can_view_analytics && <TabsTrigger value="analytics">Analytics</TabsTrigger>}
            {user.can_manage_campaigns && <TabsTrigger value="campaigns">Campaigns</TabsTrigger>}
            <TabsTrigger value="reports">Reports</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Total Spend</CardTitle>
                  <BarChart3Icon className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">$12,450</div>
                  <p className="text-xs text-muted-foreground">This month</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Active Campaigns</CardTitle>
                  <Building2Icon className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">8</div>
                  <p className="text-xs text-muted-foreground">Across {client.allowed_platforms.length} platforms</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Conversions</CardTitle>
                  <UsersIcon className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">342</div>
                  <p className="text-xs text-muted-foreground">+15% from last month</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Avg. ROAS</CardTitle>
                  <BarChart3Icon className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">3.8x</div>
                  <p className="text-xs text-muted-foreground">All campaigns</p>
                </CardContent>
              </Card>
            </div>

            {/* Platform Access */}
            <Card>
              <CardHeader>
                <CardTitle>Platform Access</CardTitle>
                <CardDescription>Your campaigns are running on these platforms</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid gap-4 md:grid-cols-4">
                  {client.allowed_platforms.map((platform: string) => (
                    <div key={platform} className="flex items-center space-x-2 p-3 border rounded-lg">
                      <div className={`w-2 h-2 rounded-full bg-green-500`} />
                      <span className="capitalize">{platform}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="analytics" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Performance Analytics</CardTitle>
                <CardDescription>Detailed metrics and insights</CardDescription>
              </CardHeader>
              <CardContent>
                <p className="text-center text-gray-500 py-8">
                  Analytics dashboard would be displayed here
                </p>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="campaigns" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Campaign Management</CardTitle>
                <CardDescription>View and manage your active campaigns</CardDescription>
              </CardHeader>
              <CardContent>
                <p className="text-center text-gray-500 py-8">
                  Campaign management interface would be displayed here
                </p>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="reports" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Scheduled Reports</CardTitle>
                <CardDescription>Your automated reports and downloads</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center space-x-3">
                      <FileTextIcon className="h-5 w-5 text-gray-400" />
                      <div>
                        <p className="font-medium">Weekly Performance Report</p>
                        <p className="text-sm text-gray-600">Every Monday at 9:00 AM</p>
                      </div>
                    </div>
                    <Button variant="outline" size="sm">View Last Report</Button>
                  </div>

                  <div className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center space-x-3">
                      <FileTextIcon className="h-5 w-5 text-gray-400" />
                      <div>
                        <p className="font-medium">Monthly ROI Analysis</p>
                        <p className="text-sm text-gray-600">1st of every month</p>
                      </div>
                    </div>
                    <Button variant="outline" size="sm">View Last Report</Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}