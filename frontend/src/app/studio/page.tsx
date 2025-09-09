"use client"

import { useState } from "react"
import { LuxuryLayout } from "@/components/layout/luxury-layout"
import { MarbleCard } from "@/components/ui/marble-card"
import { GoldenButton } from "@/components/ui/golden-button"
import { LuxuryCard } from "@/components/ui/luxury-card"
import { 
  Camera, 
  Video, 
  Image as ImageIcon, 
  Wand2, 
  Layers, 
  Palette, 
  Sparkles, 
  Download, 
  Upload, 
  Play,
  Pause,
  RotateCcw,
  Crop,
  Sliders,
  Type,
  Filter,
  Zap,
  Crown,
  Scissors
} from "lucide-react"

const contentTypes = [
  {
    id: "images",
    title: "Image Studio",
    description: "Transform photos with AI-powered editing",
    icon: ImageIcon,
    features: ["Background removal", "Object replacement", "Style transfer", "Enhancement"],
    color: "gold"
  },
  {
    id: "videos", 
    title: "Video Creator",
    description: "Create stunning 30-60 second branded videos",
    icon: Video,
    features: ["Auto-editing", "Brand integration", "Music sync", "Effects"],
    color: "platinum"
  },
  {
    id: "templates",
    title: "Template Library", 
    description: "Premium templates for every occasion",
    icon: Layers,
    features: ["Social media", "Presentations", "Marketing", "Brand assets"],
    color: "gold"
  }
]

const editingTools = [
  { name: "Enhance", icon: Sparkles, description: "AI-powered enhancement" },
  { name: "Crop", icon: Crop, description: "Precision cropping tools" },
  { name: "Filters", icon: Filter, description: "Luxury filter collection" },
  { name: "Text", icon: Type, description: "Typography overlay" },
  { name: "Effects", icon: Wand2, description: "Premium visual effects" },
  { name: "Adjust", icon: Sliders, description: "Fine-tune parameters" }
]

const templates = [
  {
    category: "Social Media",
    items: [
      { name: "Instagram Story", size: "1080x1920", premium: true },
      { name: "Facebook Post", size: "1200x1200", premium: false },
      { name: "LinkedIn Banner", size: "1584x396", premium: true },
      { name: "Twitter Header", size: "1500x500", premium: false }
    ]
  },
  {
    category: "Marketing",
    items: [
      { name: "Email Header", size: "600x200", premium: true },
      { name: "Blog Banner", size: "1200x600", premium: true },
      { name: "Ad Creative", size: "1080x1080", premium: true },
      { name: "Presentation", size: "1920x1080", premium: false }
    ]
  }
]

export default function VisualStudio() {
  const [activeContent, setActiveContent] = useState("images")
  const [selectedTemplate, setSelectedTemplate] = useState<string | null>(null)
  const [currentProject, setCurrentProject] = useState<any>(null)

  const renderImageStudio = () => (
    <div className="space-y-8">
      {/* Nano Banana Integration Placeholder */}
      <MarbleCard variant="obsidian" veining="gold" glow className="text-center">
        <div className="space-y-6 py-12">
          <div className="w-20 h-20 mx-auto bg-gradient-to-br from-[hsl(var(--gold-24k))] to-[hsl(var(--gold-pure))] rounded-full flex items-center justify-center">
            <Zap className="w-10 h-10 text-[hsl(var(--obsidian))]" />
          </div>
          <div className="space-y-3">
            <h3 className="font-heading text-2xl text-[hsl(var(--gold-24k))]">
              Nano Banana Integration
            </h3>
            <p className="text-[hsl(var(--ivory))] opacity-80 max-w-md mx-auto">
              Ultra-sophisticated AI image editing powered by Nano Banana technology. 
              Professional-grade tools meet luxury interface design.
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-4 mt-8">
            <GoldenButton variant="liquid-24k" icon={<Upload className="w-4 h-4" />}>
              Upload Image
            </GoldenButton>
            <GoldenButton variant="obsidian" icon={<Camera className="w-4 h-4" />}>
              Take Photo
            </GoldenButton>
          </div>
        </div>
      </MarbleCard>

      {/* Editing Tools */}
      <div className="space-y-4">
        <h3 className="font-heading text-xl text-[hsl(var(--gold-24k))]">
          Premium Editing Tools
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {editingTools.map((tool) => (
            <MarbleCard
              key={tool.name}
              variant="charcoal"
              veining="subtle"
              className="cursor-pointer hover:shadow-[var(--glow-gold-subtle)] transition-all duration-300 text-center"
            >
              <div className="space-y-3">
                <tool.icon className="w-8 h-8 text-[hsl(var(--gold-24k))] mx-auto" />
                <div>
                  <div className="font-medium text-[hsl(var(--ivory))] text-sm">
                    {tool.name}
                  </div>
                  <div className="text-xs text-[hsl(var(--silver))] opacity-70">
                    {tool.description}
                  </div>
                </div>
              </div>
            </MarbleCard>
          ))}
        </div>
      </div>

      {/* Recent Projects */}
      <div className="space-y-4">
        <h3 className="font-heading text-xl text-[hsl(var(--gold-24k))]">
          Recent Projects
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <MarbleCard
              key={i}
              variant="onyx"
              veining="gold"
              glow
              className="cursor-pointer group"
            >
              <div className="aspect-video bg-gradient-to-br from-[hsl(var(--midnight))] to-[hsl(var(--carbon))] rounded-lg mb-4 flex items-center justify-center">
                <ImageIcon className="w-12 h-12 text-[hsl(var(--silver))] opacity-50" />
              </div>
              <div className="space-y-2">
                <h4 className="font-medium text-[hsl(var(--ivory))]">
                  Project {i}
                </h4>
                <p className="text-sm text-[hsl(var(--silver))] opacity-80">
                  Last edited 2 days ago
                </p>
              </div>
              <div className="flex gap-2 mt-4">
                <GoldenButton size="sm" variant="obsidian" className="flex-1">
                  Edit
                </GoldenButton>
                <GoldenButton size="sm" variant="marble" icon={<Download className="w-4 h-4" />} />
              </div>
            </MarbleCard>
          ))}
        </div>
      </div>
    </div>
  )

  const renderVideoCreator = () => (
    <div className="space-y-8">
      <MarbleCard variant="obsidian" veining="platinum" glow className="text-center">
        <div className="space-y-6 py-12">
          <div className="w-20 h-20 mx-auto bg-gradient-to-br from-[hsl(var(--platinum))] to-[hsl(var(--silver))] rounded-full flex items-center justify-center">
            <Video className="w-10 h-10 text-[hsl(var(--obsidian))]" />
          </div>
          <div className="space-y-3">
            <h3 className="font-heading text-2xl text-[hsl(var(--gold-24k))]">
              Video Creator Studio
            </h3>
            <p className="text-[hsl(var(--ivory))] opacity-80 max-w-md mx-auto">
              Create professional 30-60 second branded videos with AI-powered editing, 
              automatic music synchronization, and brand integration.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4 max-w-sm mx-auto mt-8">
            <GoldenButton variant="liquid-24k" icon={<Upload className="w-4 h-4" />}>
              Upload Clips
            </GoldenButton>
            <GoldenButton variant="platinum" icon={<Wand2 className="w-4 h-4" />}>
              AI Generate
            </GoldenButton>
          </div>
        </div>
      </MarbleCard>

      {/* Video Tools */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {[
          { name: "Auto-Edit", icon: Scissors, desc: "AI video assembly" },
          { name: "Brand Kit", icon: Crown, desc: "Logo & color integration" },
          { name: "Music Sync", icon: Play, desc: "Rhythm-based editing" },
          { name: "Effects", icon: Sparkles, desc: "Premium transitions" }
        ].map((tool) => (
          <MarbleCard
            key={tool.name}
            variant="midnight"
            veining="platinum"
            className="cursor-pointer text-center hover:shadow-[var(--glow-platinum)] transition-all duration-300"
          >
            <div className="space-y-4">
              <tool.icon className="w-12 h-12 text-[hsl(var(--platinum))] mx-auto" />
              <div>
                <h4 className="font-medium text-[hsl(var(--ivory))] mb-1">
                  {tool.name}
                </h4>
                <p className="text-sm text-[hsl(var(--silver))] opacity-80">
                  {tool.desc}
                </p>
              </div>
            </div>
          </MarbleCard>
        ))}
      </div>
    </div>
  )

  const renderTemplateLibrary = () => (
    <div className="space-y-8">
      {templates.map((category) => (
        <div key={category.category} className="space-y-4">
          <h3 className="font-heading text-xl text-[hsl(var(--gold-24k))]">
            {category.category}
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {category.items.map((template) => (
              <MarbleCard
                key={template.name}
                variant="charcoal"
                veining={template.premium ? "gold" : "subtle"}
                glow={template.premium}
                className={`cursor-pointer group transition-all duration-300 ${
                  selectedTemplate === template.name 
                    ? 'ring-2 ring-[hsl(var(--gold-24k))] shadow-[var(--glow-gold-medium)]' 
                    : ''
                }`}
                onClick={() => setSelectedTemplate(template.name)}
              >
                <div className="space-y-4">
                  <div className="aspect-video bg-gradient-to-br from-[hsl(var(--midnight))] to-[hsl(var(--carbon))] rounded-lg flex items-center justify-center relative">
                    <Layers className="w-8 h-8 text-[hsl(var(--silver))] opacity-50" />
                    {template.premium && (
                      <div className="absolute top-2 right-2">
                        <Crown className="w-4 h-4 text-[hsl(var(--gold-24k))]" />
                      </div>
                    )}
                  </div>
                  <div className="space-y-1">
                    <h4 className="font-medium text-[hsl(var(--ivory))]">
                      {template.name}
                    </h4>
                    <p className="text-sm text-[hsl(var(--silver))] opacity-80">
                      {template.size}
                    </p>
                  </div>
                  <GoldenButton 
                    size="sm" 
                    variant={template.premium ? "liquid-24k" : "obsidian"}
                    className="w-full"
                  >
                    Use Template
                  </GoldenButton>
                </div>
              </MarbleCard>
            ))}
          </div>
        </div>
      ))}
    </div>
  )

  const renderContent = () => {
    switch (activeContent) {
      case "images": return renderImageStudio()
      case "videos": return renderVideoCreator()  
      case "templates": return renderTemplateLibrary()
      default: return renderImageStudio()
    }
  }

  return (
    <LuxuryLayout variant="studio" showParticles showAmbientGlow>
      <div className="container mx-auto px-6 py-12">
        {/* Header */}
        <div className="text-center space-y-6 mb-12">
          <h1 className="font-display text-6xl md:text-7xl text-[hsl(var(--gold-24k))] leading-tight">
            Visual Content Studio
          </h1>
          <p className="text-xl text-[hsl(var(--ivory))] opacity-80 max-w-2xl mx-auto leading-relaxed">
            Where visual excellence meets AI innovation. Create, edit, and transform your content with luxury-grade precision.
          </p>
        </div>

        {/* Content Type Selector */}
        <div className="mb-12">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto">
            {contentTypes.map((type) => {
              const IconComponent = type.icon
              const isActive = activeContent === type.id
              
              return (
                <MarbleCard
                  key={type.id}
                  variant={isActive ? "obsidian" : "onyx"}
                  veining={type.color as any}
                  glow={isActive}
                  className={`cursor-pointer transition-all duration-300 text-center ${
                    isActive 
                      ? 'ring-2 ring-[hsl(var(--gold-24k))] shadow-[var(--glow-gold-medium)]' 
                      : 'hover:shadow-[var(--glow-gold-subtle)]'
                  }`}
                  onClick={() => setActiveContent(type.id)}
                >
                  <div className="space-y-4">
                    <div className={`w-16 h-16 mx-auto rounded-full flex items-center justify-center ${
                      type.color === 'gold' 
                        ? 'bg-gradient-to-br from-[hsl(var(--gold-24k))] to-[hsl(var(--gold-pure))]'
                        : 'bg-gradient-to-br from-[hsl(var(--platinum))] to-[hsl(var(--silver))]'
                    }`}>
                      <IconComponent className="w-8 h-8 text-[hsl(var(--obsidian))]" />
                    </div>
                    <div className="space-y-2">
                      <h3 className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                        {type.title}
                      </h3>
                      <p className="text-[hsl(var(--ivory))] opacity-80 text-sm">
                        {type.description}
                      </p>
                    </div>
                    <div className="space-y-1">
                      {type.features.map((feature, index) => (
                        <div key={index} className="text-xs text-[hsl(var(--silver))] opacity-70">
                          • {feature}
                        </div>
                      ))}
                    </div>
                  </div>
                </MarbleCard>
              )
            })}
          </div>
        </div>

        {/* Main Content Area */}
        <LuxuryCard variant="obsidian" glow="gold" particles>
          <div className="min-h-[600px]">
            {renderContent()}
          </div>
        </LuxuryCard>
      </div>
    </LuxuryLayout>
  )
}