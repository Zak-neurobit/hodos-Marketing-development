"use client"

import { useState } from "react"
import { LuxuryLayout } from "@/components/layout/luxury-layout"
import { MarbleCard } from "@/components/ui/marble-card"
import { GoldenButton } from "@/components/ui/golden-button"
import { LuxuryCard } from "@/components/ui/luxury-card"
import { 
  ChevronRight, 
  ChevronLeft, 
  Sparkles, 
  Crown, 
  Palette, 
  Target, 
  Heart, 
  Lightbulb,
  Download,
  CheckCircle
} from "lucide-react"

interface BrandData {
  name: string
  industry: string
  voice: {
    personality: string
    tone: string
    formality: number
    creativity: number
  }
  vision: string
  mission: string
  values: string[]
  colors: {
    primary: string
    secondary: string
    accent: string
  }
  targetAudience: {
    demographics: string
    psychographics: string
    painPoints: string[]
  }
}

const steps = [
  { id: 1, title: "Brand Essence", icon: Sparkles, description: "Define your brand's core identity" },
  { id: 2, title: "Voice & Personality", icon: Crown, description: "Craft your brand's unique voice" },
  { id: 3, title: "Visual Identity", icon: Palette, description: "Design your visual language" },
  { id: 4, title: "Mission & Vision", icon: Target, description: "Articulate your purpose" },
  { id: 5, title: "Values & Culture", icon: Heart, description: "Establish your principles" },
  { id: 6, title: "Brand Book Creation", icon: Lightbulb, description: "Generate your complete guide" }
]

const voicePersonalities = [
  { name: "Sophisticated", description: "Refined, elegant, and discerning", emoji: "👑" },
  { name: "Innovative", description: "Forward-thinking and cutting-edge", emoji: "⚡" },
  { name: "Trustworthy", description: "Reliable, honest, and dependable", emoji: "🛡️" },
  { name: "Playful", description: "Fun, energetic, and creative", emoji: "🎨" },
  { name: "Authoritative", description: "Expert, confident, and leading", emoji: "🎯" },
  { name: "Compassionate", description: "Caring, empathetic, and human", emoji: "💝" }
]

const industries = [
  "Technology & Software", "Healthcare & Medical", "Finance & Banking", "Legal Services",
  "Real Estate", "E-commerce & Retail", "Education", "Consulting", "Manufacturing",
  "Entertainment & Media", "Fashion & Beauty", "Food & Beverage", "Travel & Hospitality"
]

export default function BrandAtelier() {
  const [currentStep, setCurrentStep] = useState(1)
  const [brandData, setBrandData] = useState<BrandData>({
    name: "",
    industry: "",
    voice: {
      personality: "",
      tone: "",
      formality: 50,
      creativity: 50
    },
    vision: "",
    mission: "",
    values: [],
    colors: {
      primary: "#D4AF37",
      secondary: "#000000", 
      accent: "#FFD700"
    },
    targetAudience: {
      demographics: "",
      psychographics: "",
      painPoints: []
    }
  })

  const nextStep = () => {
    if (currentStep < steps.length) {
      setCurrentStep(currentStep + 1)
    }
  }

  const prevStep = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1)
    }
  }

  const renderStepContent = () => {
    switch (currentStep) {
      case 1:
        return (
          <div className="space-y-8">
            <div className="text-center space-y-4">
              <h2 className="font-heading text-4xl text-[hsl(var(--gold-24k))] mb-2">
                Brand Essence
              </h2>
              <p className="text-[hsl(var(--ivory))] text-lg opacity-80">
                Every legendary brand begins with a name and purpose
              </p>
            </div>

            <div className="grid gap-8 max-w-2xl mx-auto">
              <div className="space-y-3">
                <label className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                  Brand Name
                </label>
                <input
                  type="text"
                  value={brandData.name}
                  onChange={(e) => setBrandData(prev => ({ ...prev, name: e.target.value }))}
                  placeholder="Enter your brand name..."
                  className="w-full px-6 py-4 bg-[hsl(var(--onyx))] border border-[hsl(var(--gold-24k)/0.2)] rounded-xl text-[hsl(var(--ivory))] placeholder-[hsl(var(--silver))] focus:border-[hsl(var(--gold-24k)/0.6)] focus:outline-none focus:ring-2 focus:ring-[hsl(var(--gold-24k)/0.3)] transition-all duration-300"
                />
              </div>

              <div className="space-y-3">
                <label className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                  Industry
                </label>
                <select
                  value={brandData.industry}
                  onChange={(e) => setBrandData(prev => ({ ...prev, industry: e.target.value }))}
                  className="w-full px-6 py-4 bg-[hsl(var(--onyx))] border border-[hsl(var(--gold-24k)/0.2)] rounded-xl text-[hsl(var(--ivory))] focus:border-[hsl(var(--gold-24k)/0.6)] focus:outline-none focus:ring-2 focus:ring-[hsl(var(--gold-24k)/0.3)] transition-all duration-300"
                >
                  <option value="">Select your industry...</option>
                  {industries.map((industry) => (
                    <option key={industry} value={industry} className="bg-[hsl(var(--midnight))]">
                      {industry}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        )

      case 2:
        return (
          <div className="space-y-8">
            <div className="text-center space-y-4">
              <h2 className="font-heading text-4xl text-[hsl(var(--gold-24k))] mb-2">
                Voice & Personality
              </h2>
              <p className="text-[hsl(var(--ivory))] text-lg opacity-80">
                How does your brand speak to the world?
              </p>
            </div>

            <div className="max-w-4xl mx-auto space-y-8">
              <div className="space-y-4">
                <label className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                  Brand Personality
                </label>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                  {voicePersonalities.map((personality) => (
                    <MarbleCard
                      key={personality.name}
                      variant="onyx"
                      veining="gold"
                      glow
                      className={`cursor-pointer transition-all duration-300 ${
                        brandData.voice.personality === personality.name
                          ? 'ring-2 ring-[hsl(var(--gold-24k))] shadow-[var(--glow-gold-medium)]'
                          : 'hover:shadow-[var(--glow-gold-subtle)]'
                      }`}
                      onClick={() => setBrandData(prev => ({
                        ...prev,
                        voice: { ...prev.voice, personality: personality.name }
                      }))}
                    >
                      <div className="text-center space-y-3 p-6">
                        <div className="text-3xl">{personality.emoji}</div>
                        <h3 className="font-heading text-[hsl(var(--gold-24k))] text-lg">
                          {personality.name}
                        </h3>
                        <p className="text-[hsl(var(--ivory))] text-sm opacity-80">
                          {personality.description}
                        </p>
                      </div>
                    </MarbleCard>
                  ))}
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-8">
                <div className="space-y-3">
                  <label className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                    Formality Level
                  </label>
                  <div className="px-4 py-6 bg-[hsl(var(--onyx))] rounded-xl border border-[hsl(var(--gold-24k)/0.2)]">
                    <div className="flex justify-between text-sm text-[hsl(var(--ivory))] opacity-60 mb-2">
                      <span>Casual</span>
                      <span>Formal</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={brandData.voice.formality}
                      onChange={(e) => setBrandData(prev => ({
                        ...prev,
                        voice: { ...prev.voice, formality: parseInt(e.target.value) }
                      }))}
                      className="w-full h-2 bg-[hsl(var(--midnight))] rounded-lg appearance-none cursor-pointer slider-thumb-gold"
                    />
                  </div>
                </div>

                <div className="space-y-3">
                  <label className="font-heading text-lg text-[hsl(var(--gold-24k))]">
                    Creativity Level
                  </label>
                  <div className="px-4 py-6 bg-[hsl(var(--onyx))] rounded-xl border border-[hsl(var(--gold-24k)/0.2)]">
                    <div className="flex justify-between text-sm text-[hsl(var(--ivory))] opacity-60 mb-2">
                      <span>Conservative</span>
                      <span>Creative</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={brandData.voice.creativity}
                      onChange={(e) => setBrandData(prev => ({
                        ...prev,
                        voice: { ...prev.voice, creativity: parseInt(e.target.value) }
                      }))}
                      className="w-full h-2 bg-[hsl(var(--midnight))] rounded-lg appearance-none cursor-pointer slider-thumb-gold"
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>
        )

      case 6:
        return (
          <div className="space-y-8">
            <div className="text-center space-y-4">
              <CheckCircle className="w-20 h-20 text-[hsl(var(--gold-24k))] mx-auto mb-6" />
              <h2 className="font-heading text-4xl text-[hsl(var(--gold-24k))] mb-2">
                Brand Book Complete
              </h2>
              <p className="text-[hsl(var(--ivory))] text-lg opacity-80">
                Your luxury brand guide is ready for download
              </p>
            </div>

            <div className="max-w-2xl mx-auto">
              <MarbleCard variant="obsidian" veining="gold" glow className="text-center">
                <div className="space-y-6">
                  <div className="space-y-2">
                    <h3 className="font-heading text-2xl text-[hsl(var(--gold-24k))]">
                      {brandData.name || "Your Brand"} Brand Book
                    </h3>
                    <p className="text-[hsl(var(--ivory))] opacity-80">
                      Complete brand guidelines and identity system
                    </p>
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div className="text-left space-y-2">
                      <div className="text-[hsl(var(--gold-24k))] font-medium">Includes:</div>
                      <ul className="text-[hsl(var(--ivory))] opacity-80 space-y-1">
                        <li>• Brand Identity Guidelines</li>
                        <li>• Voice & Tone Guide</li>
                        <li>• Visual Style System</li>
                        <li>• Logo Usage Rules</li>
                      </ul>
                    </div>
                    <div className="text-left space-y-2">
                      <div className="text-[hsl(var(--gold-24k))] font-medium">Plus:</div>
                      <ul className="text-[hsl(var(--ivory))] opacity-80 space-y-1">
                        <li>• Color Palette</li>
                        <li>• Typography System</li>
                        <li>• Brand Applications</li>
                        <li>• Usage Examples</li>
                      </ul>
                    </div>
                  </div>

                  <GoldenButton
                    variant="divine"
                    size="lg"
                    icon={<Download className="w-5 h-5" />}
                    iconPosition="left"
                    className="mt-8"
                  >
                    Download Brand Book
                  </GoldenButton>
                </div>
              </MarbleCard>
            </div>
          </div>
        )

      default:
        return (
          <div className="text-center py-20">
            <h2 className="font-heading text-3xl text-[hsl(var(--gold-24k))] mb-4">
              Step {currentStep} Coming Soon
            </h2>
            <p className="text-[hsl(var(--ivory))] opacity-80">
              This section of the Brand Atelier is being crafted with luxury precision.
            </p>
          </div>
        )
    }
  }

  return (
    <LuxuryLayout variant="atelier" showParticles showAmbientGlow>
      <div className="container mx-auto px-6 py-12">
        {/* Header */}
        <div className="text-center space-y-6 mb-12">
          <h1 className="font-display text-6xl md:text-7xl text-[hsl(var(--gold-24k))] leading-tight">
            Brand Atelier
          </h1>
          <p className="text-xl text-[hsl(var(--ivory))] opacity-80 max-w-2xl mx-auto leading-relaxed">
            Where legendary brands are born. Craft your identity with the precision of a master artisan.
          </p>
        </div>

        {/* Progress Steps */}
        <div className="mb-16">
          <div className="flex flex-wrap justify-center items-center gap-4 md:gap-8">
            {steps.map((step, index) => {
              const IconComponent = step.icon
              const isActive = currentStep === step.id
              const isCompleted = currentStep > step.id
              
              return (
                <div key={step.id} className="flex items-center">
                  <div className={`
                    flex items-center space-x-3 px-4 py-2 rounded-full transition-all duration-300
                    ${isActive ? 'bg-[hsl(var(--gold-24k)/0.2)] border border-[hsl(var(--gold-24k))]' : 
                      isCompleted ? 'bg-[hsl(var(--gold-24k)/0.1)] border border-[hsl(var(--gold-24k)/0.5)]' :
                      'bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))]'}
                  `}>
                    <div className={`
                      w-8 h-8 rounded-full flex items-center justify-center
                      ${isActive ? 'bg-[hsl(var(--gold-24k))] text-[hsl(var(--obsidian))]' :
                        isCompleted ? 'bg-[hsl(var(--gold-24k)/0.7)] text-[hsl(var(--obsidian))]' :
                        'bg-[hsl(var(--midnight))] text-[hsl(var(--silver))]'}
                    `}>
                      <IconComponent className="w-4 h-4" />
                    </div>
                    <div className="hidden md:block">
                      <div className={`text-sm font-medium ${
                        isActive || isCompleted ? 'text-[hsl(var(--gold-24k))]' : 'text-[hsl(var(--silver))]'
                      }`}>
                        {step.title}
                      </div>
                    </div>
                  </div>
                  
                  {index < steps.length - 1 && (
                    <ChevronRight className="w-5 h-5 text-[hsl(var(--carbon))] mx-2 hidden lg:block" />
                  )}
                </div>
              )
            })}
          </div>
        </div>

        {/* Step Content */}
        <LuxuryCard variant="obsidian" glow="gold" particles className="mb-12">
          <div className="min-h-[600px] flex items-center justify-center">
            {renderStepContent()}
          </div>
        </LuxuryCard>

        {/* Navigation */}
        <div className="flex justify-between items-center">
          <GoldenButton
            variant="obsidian"
            size="lg"
            icon={<ChevronLeft className="w-5 h-5" />}
            iconPosition="left"
            onClick={prevStep}
            disabled={currentStep === 1}
          >
            Previous
          </GoldenButton>

          <div className="text-center">
            <div className="text-[hsl(var(--gold-24k))] font-heading text-lg">
              Step {currentStep} of {steps.length}
            </div>
          </div>

          <GoldenButton
            variant="liquid-24k"
            size="lg"
            icon={<ChevronRight className="w-5 h-5" />}
            iconPosition="right"
            onClick={nextStep}
            disabled={currentStep === steps.length}
          >
            {currentStep === steps.length ? 'Complete' : 'Next'}
          </GoldenButton>
        </div>
      </div>
    </LuxuryLayout>
  )
}