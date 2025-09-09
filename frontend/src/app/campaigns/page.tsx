"use client"

import { useState, useRef, useCallback } from "react"
import { LuxuryLayout } from "@/components/layout/luxury-layout"
import { MarbleCard } from "@/components/ui/marble-card"
import { GoldenButton } from "@/components/ui/golden-button"
import { LuxuryCard } from "@/components/ui/luxury-card"
import { 
  Plus,
  Target,
  Palette,
  BarChart3,
  Calendar,
  Users,
  DollarSign,
  Globe,
  Instagram,
  Facebook,
  Linkedin,
  Twitter,
  Youtube,
  Mail,
  Smartphone,
  Monitor,
  Tablet,
  Eye,
  MousePointer,
  TrendingUp,
  Settings,
  Copy,
  Edit,
  Trash2,
  Play,
  Pause,
  MoreVertical,
  Crown,
  Sparkles
} from "lucide-react"

interface Campaign {
  id: string
  name: string
  status: "draft" | "active" | "paused" | "completed"
  budget: number
  spent: number
  impressions: number
  clicks: number
  conversions: number
  platforms: string[]
  startDate: string
  endDate: string
  objective: string
}

interface CampaignElement {
  id: string
  type: "text" | "image" | "video" | "cta" | "audience" | "budget"
  content: any
  position: { x: number; y: number }
  size: { width: number; height: number }
}

const platforms = [
  { id: "google", name: "Google Ads", icon: Globe, color: "#4285F4" },
  { id: "meta", name: "Meta Ads", icon: Facebook, color: "#1877F2" },
  { id: "linkedin", name: "LinkedIn", icon: Linkedin, color: "#0A66C2" },
  { id: "tiktok", name: "TikTok", icon: Smartphone, color: "#000000" },
  { id: "youtube", name: "YouTube", icon: Youtube, color: "#FF0000" },
  { id: "instagram", name: "Instagram", icon: Instagram, color: "#E4405F" },
  { id: "twitter", name: "Twitter", icon: Twitter, color: "#1DA1F2" },
  { id: "email", name: "Email", icon: Mail, color: "#34D399" }
]

const campaignObjectives = [
  { id: "awareness", name: "Brand Awareness", icon: Eye, description: "Maximize reach and impressions" },
  { id: "traffic", name: "Website Traffic", icon: MousePointer, description: "Drive visitors to your site" },
  { id: "leads", name: "Lead Generation", icon: Users, description: "Capture qualified prospects" },
  { id: "sales", name: "Sales Conversion", icon: DollarSign, description: "Drive direct purchases" },
  { id: "engagement", name: "Engagement", icon: TrendingUp, description: "Increase interaction rates" }
]

const mockCampaigns: Campaign[] = [
  {
    id: "1",
    name: "Q4 Brand Awareness Campaign",
    status: "active",
    budget: 10000,
    spent: 3200,
    impressions: 45000,
    clicks: 1200,
    conversions: 45,
    platforms: ["google", "meta", "linkedin"],
    startDate: "2024-10-01",
    endDate: "2024-12-31",
    objective: "awareness"
  },
  {
    id: "2", 
    name: "Holiday Sales Drive",
    status: "draft",
    budget: 15000,
    spent: 0,
    impressions: 0,
    clicks: 0,
    conversions: 0,
    platforms: ["meta", "instagram", "youtube"],
    startDate: "2024-11-15",
    endDate: "2024-12-25",
    objective: "sales"
  }
]

export default function CampaignCouture() {
  const [campaigns, setCampaigns] = useState<Campaign[]>(mockCampaigns)
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null)
  const [showBuilder, setShowBuilder] = useState(false)
  const [builderElements, setBuilderElements] = useState<CampaignElement[]>([])
  const [draggedElement, setDraggedElement] = useState<string | null>(null)

  const canvasRef = useRef<HTMLDivElement>(null)

  const handleDragStart = useCallback((elementType: string) => {
    setDraggedElement(elementType)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    if (!draggedElement || !canvasRef.current) return

    const rect = canvasRef.current.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top

    const newElement: CampaignElement = {
      id: `${draggedElement}-${Date.now()}`,
      type: draggedElement as any,
      content: getDefaultContent(draggedElement),
      position: { x, y },
      size: { width: 200, height: 100 }
    }

    setBuilderElements(prev => [...prev, newElement])
    setDraggedElement(null)
  }, [draggedElement])

  const getDefaultContent = (type: string) => {
    switch (type) {
      case "text": return { text: "Your message here", style: "heading" }
      case "image": return { src: "/placeholder-image.jpg", alt: "Campaign image" }
      case "video": return { src: "/placeholder-video.mp4", thumbnail: "/video-thumb.jpg" }
      case "cta": return { text: "Click Here", link: "#", style: "primary" }
      case "audience": return { targeting: "25-45, Interested in Marketing" }
      case "budget": return { daily: 100, total: 3000 }
      default: return {}
    }
  }

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0
    }).format(amount)
  }

  const formatNumber = (num: number) => {
    return new Intl.NumberFormat('en-US').format(num)
  }

  const getStatusColor = (status: Campaign['status']) => {
    switch (status) {
      case "active": return "text-green-400"
      case "paused": return "text-yellow-400" 
      case "draft": return "text-[hsl(var(--silver))]"
      case "completed": return "text-blue-400"
      default: return "text-[hsl(var(--silver))]"
    }
  }

  const renderCampaignList = () => (
    <div className="space-y-8">
      {/* Create New Campaign */}
      <div className="flex justify-between items-center">
        <h2 className="font-heading text-2xl text-[hsl(var(--gold-24k))]">
          Campaign Portfolio
        </h2>
        <GoldenButton 
          variant="liquid-24k" 
          icon={<Plus className="w-5 h-5" />}
          onClick={() => setShowBuilder(true)}
        >
          Create Campaign
        </GoldenButton>
      </div>

      {/* Campaign Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {campaigns.map((campaign) => {
          const objective = campaignObjectives.find(obj => obj.id === campaign.objective)
          const ObjectiveIcon = objective?.icon || Target
          
          return (
            <MarbleCard
              key={campaign.id}
              variant="obsidian"
              veining="gold"
              glow
              className="cursor-pointer hover:shadow-[var(--glow-gold-medium)] transition-all duration-300"
              onClick={() => setSelectedCampaign(campaign)}
            >
              <div className="space-y-6">
                {/* Header */}
                <div className="flex items-start justify-between">
                  <div className="space-y-2">
                    <h3 className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                      {campaign.name}
                    </h3>
                    <div className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${
                        campaign.status === 'active' ? 'bg-green-400' :
                        campaign.status === 'paused' ? 'bg-yellow-400' :
                        campaign.status === 'draft' ? 'bg-[hsl(var(--silver))]' :
                        'bg-blue-400'
                      }`} />
                      <span className={`text-sm font-medium ${getStatusColor(campaign.status)}`}>
                        {campaign.status.charAt(0).toUpperCase() + campaign.status.slice(1)}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <ObjectiveIcon className="w-5 h-5 text-[hsl(var(--gold-24k))]" />
                    <button className="p-1 rounded-full hover:bg-[hsl(var(--onyx))] transition-colors">
                      <MoreVertical className="w-4 h-4 text-[hsl(var(--silver))]" />
                    </button>
                  </div>
                </div>

                {/* Platforms */}
                <div className="flex flex-wrap gap-2">
                  {campaign.platforms.map((platformId) => {
                    const platform = platforms.find(p => p.id === platformId)
                    if (!platform) return null
                    const PlatformIcon = platform.icon
                    
                    return (
                      <div 
                        key={platformId}
                        className="flex items-center gap-2 px-3 py-1 bg-[hsl(var(--onyx))] rounded-full border border-[hsl(var(--carbon))]"
                      >
                        <PlatformIcon className="w-3 h-3" style={{ color: platform.color }} />
                        <span className="text-xs text-[hsl(var(--ivory))]">
                          {platform.name}
                        </span>
                      </div>
                    )
                  })}
                </div>

                {/* Metrics */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-1">
                    <div className="text-xs text-[hsl(var(--silver))] opacity-80">Budget</div>
                    <div className="text-sm text-[hsl(var(--ivory))]">
                      {formatCurrency(campaign.spent)} / {formatCurrency(campaign.budget)}
                    </div>
                    <div className="w-full bg-[hsl(var(--midnight))] rounded-full h-1.5">
                      <div 
                        className="bg-gradient-to-r from-[hsl(var(--gold-24k))] to-[hsl(var(--gold-pure))] h-1.5 rounded-full"
                        style={{ width: `${(campaign.spent / campaign.budget) * 100}%` }}
                      />
                    </div>
                  </div>
                  
                  <div className="space-y-1">
                    <div className="text-xs text-[hsl(var(--silver))] opacity-80">Performance</div>
                    <div className="flex items-center gap-2">
                      <Eye className="w-3 h-3 text-[hsl(var(--silver))]" />
                      <span className="text-sm text-[hsl(var(--ivory))]">
                        {formatNumber(campaign.impressions)}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <MousePointer className="w-3 h-3 text-[hsl(var(--silver))]" />
                      <span className="text-sm text-[hsl(var(--ivory))]">
                        {formatNumber(campaign.clicks)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex gap-2 pt-2">
                  <GoldenButton size="sm" variant="obsidian" className="flex-1">
                    <Edit className="w-4 h-4 mr-2" />
                    Edit
                  </GoldenButton>
                  <GoldenButton size="sm" variant="marble">
                    {campaign.status === 'active' ? (
                      <Pause className="w-4 h-4" />
                    ) : (
                      <Play className="w-4 h-4" />
                    )}
                  </GoldenButton>
                  <GoldenButton size="sm" variant="marble">
                    <Copy className="w-4 h-4" />
                  </GoldenButton>
                </div>
              </div>
            </MarbleCard>
          )
        })}
      </div>
    </div>
  )

  const renderCampaignBuilder = () => (
    <div className="space-y-8">
      {/* Builder Header */}
      <div className="flex items-center justify-between">
        <div className="space-y-2">
          <h2 className="font-heading text-2xl text-[hsl(var(--gold-24k))]">
            Campaign Couture Builder
          </h2>
          <p className="text-[hsl(var(--ivory))] opacity-80">
            Drag and drop elements to craft your perfect campaign
          </p>
        </div>
        <div className="flex gap-3">
          <GoldenButton variant="obsidian" onClick={() => setShowBuilder(false)}>
            Cancel
          </GoldenButton>
          <GoldenButton variant="liquid-24k">
            Launch Campaign
          </GoldenButton>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Element Palette */}
        <div className="col-span-3">
          <MarbleCard variant="charcoal" veining="subtle" className="sticky top-6">
            <div className="space-y-4">
              <h3 className="font-heading text-lg text-[hsl(var(--gold-24k))] mb-4">
                Elements
              </h3>
              
              {[
                { type: "text", icon: Edit, name: "Text Block", desc: "Headlines and copy" },
                { type: "image", icon: Monitor, name: "Image", desc: "Visual content" },
                { type: "video", icon: Play, name: "Video", desc: "Motion graphics" },
                { type: "cta", icon: MousePointer, name: "Call-to-Action", desc: "Action buttons" },
                { type: "audience", icon: Users, name: "Audience", desc: "Targeting rules" },
                { type: "budget", icon: DollarSign, name: "Budget", desc: "Spending controls" }
              ].map((element) => (
                <div
                  key={element.type}
                  draggable
                  onDragStart={() => handleDragStart(element.type)}
                  className="flex items-center gap-3 p-3 bg-[hsl(var(--onyx))] rounded-lg border border-[hsl(var(--carbon))] cursor-grab hover:border-[hsl(var(--gold-24k)/0.3)] hover:shadow-[var(--glow-gold-subtle)] transition-all duration-300"
                >
                  <element.icon className="w-5 h-5 text-[hsl(var(--gold-24k))]" />
                  <div>
                    <div className="text-sm font-medium text-[hsl(var(--ivory))]">
                      {element.name}
                    </div>
                    <div className="text-xs text-[hsl(var(--silver))] opacity-80">
                      {element.desc}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </MarbleCard>
        </div>

        {/* Canvas */}
        <div className="col-span-6">
          <MarbleCard variant="obsidian" veining="gold" className="min-h-[600px]">
            <div className="space-y-4">
              <h3 className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                Campaign Canvas
              </h3>
              
              <div
                ref={canvasRef}
                onDrop={handleDrop}
                onDragOver={(e) => e.preventDefault()}
                className="relative bg-[hsl(var(--midnight))] rounded-lg border-2 border-dashed border-[hsl(var(--carbon))] min-h-[500px] flex items-center justify-center overflow-hidden"
              >
                {builderElements.length === 0 ? (
                  <div className="text-center space-y-3">
                    <Sparkles className="w-12 h-12 text-[hsl(var(--gold-24k))] mx-auto opacity-60" />
                    <p className="text-[hsl(var(--ivory))] opacity-80">
                      Drag elements here to build your campaign
                    </p>
                  </div>
                ) : (
                  builderElements.map((element) => (
                    <div
                      key={element.id}
                      className="absolute bg-[hsl(var(--onyx))] border border-[hsl(var(--gold-24k)/0.3)] rounded-lg p-4 cursor-move hover:shadow-[var(--glow-gold-subtle)] transition-all duration-200"
                      style={{
                        left: element.position.x,
                        top: element.position.y,
                        width: element.size.width,
                        height: element.size.height
                      }}
                    >
                      <div className="text-sm text-[hsl(var(--ivory))]">
                        {element.type.charAt(0).toUpperCase() + element.type.slice(1)}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </MarbleCard>
        </div>

        {/* Properties Panel */}
        <div className="col-span-3">
          <MarbleCard variant="midnight" veining="platinum" className="sticky top-6">
            <div className="space-y-4">
              <h3 className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                Properties
              </h3>
              
              <div className="space-y-3 text-sm">
                <div className="p-3 bg-[hsl(var(--onyx))] rounded-lg border border-[hsl(var(--carbon))]">
                  <div className="text-[hsl(var(--ivory))] opacity-80">
                    Select an element to configure its properties
                  </div>
                </div>
                
                {/* Placeholder for element properties */}
                <div className="space-y-2">
                  <div className="text-[hsl(var(--gold-24k))] font-medium">Quick Actions</div>
                  <div className="grid gap-2">
                    <GoldenButton size="sm" variant="obsidian" className="justify-start">
                      <Settings className="w-4 h-4 mr-2" />
                      Campaign Settings
                    </GoldenButton>
                    <GoldenButton size="sm" variant="marble" className="justify-start">
                      <Target className="w-4 h-4 mr-2" />
                      Audience Builder
                    </GoldenButton>
                    <GoldenButton size="sm" variant="platinum" className="justify-start">
                      <BarChart3 className="w-4 h-4 mr-2" />
                      Preview & Test
                    </GoldenButton>
                  </div>
                </div>
              </div>
            </div>
          </MarbleCard>
        </div>
      </div>
    </div>
  )

  return (
    <LuxuryLayout variant="couture" showParticles showAmbientGlow>
      <div className="container mx-auto px-6 py-12">
        {/* Header */}
        <div className="text-center space-y-6 mb-12">
          <h1 className="font-display text-6xl md:text-7xl text-[hsl(var(--gold-24k))] leading-tight">
            Campaign Couture
          </h1>
          <p className="text-xl text-[hsl(var(--ivory))] opacity-80 max-w-2xl mx-auto leading-relaxed">
            Craft campaigns with the precision of haute couture. Every detail designed for maximum impact.
          </p>
        </div>

        {/* Main Content */}
        <LuxuryCard variant="obsidian" glow="gold" particles>
          {showBuilder ? renderCampaignBuilder() : renderCampaignList()}
        </LuxuryCard>
      </div>
    </LuxuryLayout>
  )
}