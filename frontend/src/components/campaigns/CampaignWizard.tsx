"use client";

import { useState } from "react";
import {
  Target,
  Users,
  FileText,
  Globe,
  Calendar,
  ChevronRight,
  ChevronLeft,
  Rocket,
  Eye,
  TrendingUp,
  ShoppingCart,
  Heart,
  Video,
  Image as ImageIcon,
  Type,
  Sparkles,
  Check,
  AlertCircle,
  Zap,
  Gift,
  Mail,
  Search,
} from "lucide-react";
import { GoldenButton } from "@/components/ui/golden-button";
import { LuxuryCard } from "@/components/ui/luxury-card";

interface CampaignWizardProps {
  onComplete: (data: CampaignData) => void;
  onCancel?: () => void;
}

export interface CampaignData {
  campaignType: string;
  campaignName: string;
  objective: string;
  audience: {
    segments: string[];
    demographics: {
      age: string;
      gender: string;
      location: string[];
    };
    interests: string[];
    customAudience?: string;
  };
  content: {
    format: string[];
    tone: string;
    templates: string[];
    aiSuggestions: boolean;
  };
  channels: {
    primary: string[];
    secondary: string[];
  };
  budget: {
    total: number;
    daily: number;
    duration: number;
    distribution: Record<string, number>;
  };
  schedule: {
    startDate: string;
    endDate: string;
    timezone: string;
    optimal: boolean;
  };
}

const campaignTypes = [
  {
    id: "brand-awareness",
    title: "Brand Awareness",
    description: "Get your brand in front of more people",
    icon: Eye,
    color: "from-purple-500 to-pink-500",
    metrics: ["Reach", "Impressions", "Brand Recall"],
  },
  {
    id: "lead-generation",
    title: "Lead Generation",
    description: "Capture qualified leads for your business",
    icon: Users,
    color: "from-blue-500 to-cyan-500",
    metrics: ["Leads", "Cost per Lead", "Conversion Rate"],
  },
  {
    id: "sales-conversion",
    title: "Drive Sales",
    description: "Convert visitors into paying customers",
    icon: ShoppingCart,
    color: "from-green-500 to-emerald-500",
    metrics: ["Sales", "ROAS", "Revenue"],
  },
  {
    id: "engagement",
    title: "Boost Engagement",
    description: "Increase interactions with your content",
    icon: Heart,
    color: "from-red-500 to-orange-500",
    metrics: ["Likes", "Shares", "Comments"],
  },
  {
    id: "traffic",
    title: "Website Traffic",
    description: "Drive more visitors to your website",
    icon: TrendingUp,
    color: "from-indigo-500 to-purple-500",
    metrics: ["Clicks", "CTR", "Sessions"],
  },
  {
    id: "special-offer",
    title: "Promote Offer",
    description: "Advertise a special promotion or discount",
    icon: Gift,
    color: "from-yellow-500 to-orange-500",
    metrics: ["Redemptions", "Revenue", "ROI"],
  },
];

const audienceSegments = [
  {
    id: "new-customers",
    label: "New Customers",
    icon: "🆕",
    description: "First-time buyers",
  },
  {
    id: "existing-customers",
    label: "Existing Customers",
    icon: "⭐",
    description: "Your loyal base",
  },
  {
    id: "lookalike",
    label: "Lookalike Audiences",
    icon: "👥",
    description: "Similar to your best customers",
  },
  {
    id: "cart-abandoners",
    label: "Cart Abandoners",
    icon: "🛒",
    description: "Almost converted",
  },
  {
    id: "high-value",
    label: "High Value Prospects",
    icon: "💎",
    description: "Premium segment",
  },
  {
    id: "re-engagement",
    label: "Re-engagement",
    icon: "🔄",
    description: "Win back inactive users",
  },
];

const contentFormats = [
  { id: "image", label: "Images", icon: ImageIcon, recommended: true },
  { id: "video", label: "Videos", icon: Video, recommended: true },
  { id: "carousel", label: "Carousel", icon: "🎠", recommended: false },
  { id: "stories", label: "Stories", icon: "📱", recommended: false },
  { id: "text", label: "Text Ads", icon: Type, recommended: false },
  { id: "dynamic", label: "Dynamic Ads", icon: Zap, recommended: true },
];

const channelOptions = [
  {
    id: "google-search",
    label: "Google Search",
    icon: Search,
    category: "search",
  },
  {
    id: "google-display",
    label: "Google Display",
    icon: Globe,
    category: "display",
  },
  { id: "facebook", label: "Facebook", icon: "📘", category: "social" },
  { id: "instagram", label: "Instagram", icon: "📷", category: "social" },
  { id: "linkedin", label: "LinkedIn", icon: "💼", category: "professional" },
  { id: "tiktok", label: "TikTok", icon: "🎵", category: "social" },
  { id: "email", label: "Email", icon: Mail, category: "direct" },
  { id: "youtube", label: "YouTube", icon: "📺", category: "video" },
];

export default function CampaignWizard({
  onComplete,
  onCancel,
}: CampaignWizardProps) {
  const [currentStep, setCurrentStep] = useState(1);
  const [campaignData, setCampaignData] = useState<CampaignData>({
    campaignType: "",
    campaignName: "",
    objective: "",
    audience: {
      segments: [],
      demographics: {
        age: "25-44",
        gender: "all",
        location: [],
      },
      interests: [],
    },
    content: {
      format: [],
      tone: "professional",
      templates: [],
      aiSuggestions: true,
    },
    channels: {
      primary: [],
      secondary: [],
    },
    budget: {
      total: 5000,
      daily: 200,
      duration: 25,
      distribution: {},
    },
    schedule: {
      startDate: "",
      endDate: "",
      timezone: "America/New_York",
      optimal: true,
    },
  });

  const totalSteps = 6;
  const progress = (currentStep / totalSteps) * 100;

  const handleNext = () => {
    if (currentStep < totalSteps) {
      setCurrentStep(currentStep + 1);
    } else {
      handleComplete();
    }
  };

  const handleBack = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1);
    }
  };

  const handleComplete = () => {
    onComplete(campaignData);
  };

  const updateData = <K extends keyof CampaignData>(
    field: K,
    value: CampaignData[K],
  ) => {
    setCampaignData((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0f1420] via-[#192d5c] to-[#0f1420] p-6">
      <div className="max-w-5xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-3xl font-heading text-white">
                Create Your Campaign ✨
              </h2>
              <p className="text-[hsl(var(--ivory))] opacity-80 mt-2">
                {"Let's build something amazing together"}
              </p>
            </div>
            {onCancel && (
              <button
                onClick={onCancel}
                className="text-[hsl(var(--ivory))] opacity-60 hover:opacity-100 transition-opacity"
              >
                Cancel
              </button>
            )}
          </div>

          {/* Progress Bar */}
          <div className="w-full h-2 bg-[hsl(var(--onyx))] rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="flex justify-between mt-2">
            {[
              "Type",
              "Audience",
              "Content",
              "Channels",
              "Budget",
              "Review",
            ].map((label, index) => (
              <div
                key={label}
                className={`text-sm ${
                  index + 1 <= currentStep
                    ? "text-[hsl(var(--gold))]"
                    : "text-[hsl(var(--ivory))] opacity-40"
                }`}
              >
                {label}
              </div>
            ))}
          </div>
        </div>

        {/* Wizard Content */}
        <LuxuryCard variant="floating" glow="gold" className="p-8">
          {/* Step 1: Campaign Type */}
          {currentStep === 1 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Target className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  {"What's Your Campaign Goal?"}
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  Choose the main objective for this campaign
                </p>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-2">
                    Campaign Name
                  </label>
                  <input
                    type="text"
                    value={campaignData.campaignName}
                    onChange={(e) => updateData("campaignName", e.target.value)}
                    className="w-full px-4 py-3 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                    placeholder="e.g., Summer Sale 2025"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-4">
                    Select Campaign Type
                  </label>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {campaignTypes.map((type) => {
                      const Icon = type.icon;
                      const isSelected = campaignData.campaignType === type.id;

                      return (
                        <button
                          key={type.id}
                          onClick={() => {
                            updateData("campaignType", type.id);
                            updateData("objective", type.title);
                          }}
                          className={`p-6 rounded-xl border-2 transition-all ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)] scale-105"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <div
                            className={`p-3 rounded-lg bg-gradient-to-br ${type.color} mx-auto w-fit mb-3`}
                          >
                            <Icon className="w-8 h-8 text-white" />
                          </div>
                          <div className="font-medium text-white mb-2">
                            {type.title}
                          </div>
                          <div className="text-xs text-[hsl(var(--ivory))] opacity-70 mb-3">
                            {type.description}
                          </div>
                          <div className="flex flex-wrap gap-1 justify-center">
                            {type.metrics.map((metric) => (
                              <span
                                key={metric}
                                className="text-xs px-2 py-1 bg-[hsl(var(--carbon))] rounded-full text-[hsl(var(--gold))]"
                              >
                                {metric}
                              </span>
                            ))}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 2: Audience Builder */}
          {currentStep === 2 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Users className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Build Your Audience
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  {"Let's find the perfect people for your campaign"}
                </p>
              </div>

              <div className="space-y-6">
                {/* Audience Segments */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Select Audience Segments
                  </label>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {audienceSegments.map((segment) => {
                      const isSelected =
                        campaignData.audience.segments.includes(segment.id);
                      return (
                        <button
                          key={segment.id}
                          onClick={() => {
                            setCampaignData((prev) => ({
                              ...prev,
                              audience: {
                                ...prev.audience,
                                segments: isSelected
                                  ? prev.audience.segments.filter(
                                      (s) => s !== segment.id,
                                    )
                                  : [...prev.audience.segments, segment.id],
                              },
                            }));
                          }}
                          className={`p-4 rounded-lg border-2 transition-all flex items-center gap-3 ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <span className="text-2xl">{segment.icon}</span>
                          <div className="flex-1 text-left">
                            <div className="font-medium text-white">
                              {segment.label}
                            </div>
                            <div className="text-xs text-[hsl(var(--ivory))] opacity-70">
                              {segment.description}
                            </div>
                          </div>
                          {isSelected && (
                            <Check className="w-5 h-5 text-[hsl(var(--gold))]" />
                          )}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Demographics */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Demographics
                  </label>
                  <div className="grid grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                        Age Range
                      </label>
                      <select
                        value={campaignData.audience.demographics.age}
                        onChange={(e) => {
                          setCampaignData((prev) => ({
                            ...prev,
                            audience: {
                              ...prev.audience,
                              demographics: {
                                ...prev.audience.demographics,
                                age: e.target.value,
                              },
                            },
                          }));
                        }}
                        className="w-full px-3 py-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                      >
                        <option value="18-24">18-24</option>
                        <option value="25-34">25-34</option>
                        <option value="25-44">25-44</option>
                        <option value="35-54">35-54</option>
                        <option value="45+">45+</option>
                        <option value="all">All Ages</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                        Gender
                      </label>
                      <select
                        value={campaignData.audience.demographics.gender}
                        onChange={(e) => {
                          setCampaignData((prev) => ({
                            ...prev,
                            audience: {
                              ...prev.audience,
                              demographics: {
                                ...prev.audience.demographics,
                                gender: e.target.value,
                              },
                            },
                          }));
                        }}
                        className="w-full px-3 py-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                      >
                        <option value="all">All Genders</option>
                        <option value="male">Male</option>
                        <option value="female">Female</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                        Location
                      </label>
                      <input
                        type="text"
                        placeholder="e.g., New York"
                        className="w-full px-3 py-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>

                {/* AI Suggestion */}
                <div className="p-4 bg-gradient-to-br from-[hsl(var(--gold)/0.1)] to-[hsl(var(--champagne-gold)/0.1)] rounded-lg border border-[hsl(var(--gold)/0.3)]">
                  <div className="flex items-start gap-3">
                    <Sparkles className="w-5 h-5 text-[hsl(var(--gold))] flex-shrink-0 mt-0.5" />
                    <div>
                      <div className="text-sm font-medium text-white mb-1">
                        AI Recommendation
                      </div>
                      <div className="text-xs text-[hsl(var(--ivory))] opacity-80">
                        Based on your campaign type, we recommend targeting{" "}
                        {'"'}New Customers{'"'} and {'"'}Lookalike Audiences
                        {'"'}
                        for maximum reach and conversion potential.
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 3: Content Creation */}
          {currentStep === 3 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <FileText className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Create Your Content
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  Choose formats and let AI help with creative ideas
                </p>
              </div>

              <div className="space-y-6">
                {/* Content Formats */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Select Content Formats
                  </label>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                    {contentFormats.map((format) => {
                      const isSelected = campaignData.content.format.includes(
                        format.id,
                      );
                      const Icon =
                        typeof format.icon === "string" ? null : format.icon;

                      return (
                        <button
                          key={format.id}
                          onClick={() => {
                            setCampaignData((prev) => ({
                              ...prev,
                              content: {
                                ...prev.content,
                                format: isSelected
                                  ? prev.content.format.filter(
                                      (f) => f !== format.id,
                                    )
                                  : [...prev.content.format, format.id],
                              },
                            }));
                          }}
                          className={`p-4 rounded-lg border-2 transition-all relative ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          {format.recommended && (
                            <span className="absolute top-2 right-2 text-xs px-2 py-1 bg-[hsl(var(--gold))] text-[hsl(var(--obsidian))] rounded-full font-bold">
                              BEST
                            </span>
                          )}
                          <div className="text-center">
                            {Icon ? (
                              <Icon className="w-8 h-8 mx-auto mb-2 text-[hsl(var(--gold))]" />
                            ) : (
                              <span className="text-2xl block mb-2">
                                {format.icon}
                              </span>
                            )}
                            <div className="text-sm text-white">
                              {format.label}
                            </div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Content Tone */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Content Tone & Style
                  </label>
                  <div className="grid grid-cols-4 gap-3">
                    {["Professional", "Casual", "Playful", "Urgent"].map(
                      (tone) => (
                        <button
                          key={tone}
                          onClick={() => {
                            setCampaignData((prev) => ({
                              ...prev,
                              content: {
                                ...prev.content,
                                tone: tone.toLowerCase(),
                              },
                            }));
                          }}
                          className={`py-2 px-4 rounded-lg border-2 transition-all ${
                            campaignData.content.tone === tone.toLowerCase()
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <span className="text-sm text-white">{tone}</span>
                        </button>
                      ),
                    )}
                  </div>
                </div>

                {/* AI Content Generator */}
                <div className="p-6 bg-[hsl(var(--onyx))] rounded-xl border border-[hsl(var(--carbon))]">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-gradient-to-br from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] rounded-lg">
                        <Sparkles className="w-6 h-6 text-[hsl(var(--obsidian))]" />
                      </div>
                      <div>
                        <h4 className="font-medium text-white">
                          AI Content Assistant
                        </h4>
                        <p className="text-xs text-[hsl(var(--ivory))] opacity-70">
                          Generate headlines and copy instantly
                        </p>
                      </div>
                    </div>
                    <GoldenButton size="sm" variant="obsidian">
                      Generate Ideas
                    </GoldenButton>
                  </div>

                  <div className="space-y-3">
                    <div className="p-3 bg-[hsl(var(--carbon))] rounded-lg">
                      <div className="text-xs text-[hsl(var(--gold))] mb-1">
                        Suggested Headline
                      </div>
                      <div className="text-sm text-white">
                        {"Transform Your Business Today - Limited Time Offer!"}
                      </div>
                    </div>
                    <div className="p-3 bg-[hsl(var(--carbon))] rounded-lg">
                      <div className="text-xs text-[hsl(var(--gold))] mb-1">
                        Suggested Description
                      </div>
                      <div className="text-sm text-white">
                        {
                          "Discover how thousands are achieving success with our proven solution..."
                        }
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 4: Channel Selection */}
          {currentStep === 4 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Globe className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Choose Your Channels
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  Select where your campaign will run
                </p>
              </div>

              <div className="space-y-6">
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Primary Channels (Recommended)
                  </label>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {channelOptions.slice(0, 4).map((channel) => {
                      const isSelected = campaignData.channels.primary.includes(
                        channel.id,
                      );
                      const Icon =
                        typeof channel.icon === "string" ? null : channel.icon;

                      return (
                        <button
                          key={channel.id}
                          onClick={() => {
                            setCampaignData((prev) => ({
                              ...prev,
                              channels: {
                                ...prev.channels,
                                primary: isSelected
                                  ? prev.channels.primary.filter(
                                      (c) => c !== channel.id,
                                    )
                                  : [...prev.channels.primary, channel.id],
                              },
                            }));
                          }}
                          className={`p-4 rounded-lg border-2 transition-all ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <div className="text-center">
                            {Icon ? (
                              <Icon className="w-6 h-6 mx-auto mb-2 text-[hsl(var(--gold))]" />
                            ) : (
                              <span className="text-2xl block mb-2">
                                {channel.icon}
                              </span>
                            )}
                            <div className="text-sm text-white">
                              {channel.label}
                            </div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Additional Channels (Optional)
                  </label>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {channelOptions.slice(4).map((channel) => {
                      const isSelected =
                        campaignData.channels.secondary.includes(channel.id);
                      const Icon =
                        typeof channel.icon === "string" ? null : channel.icon;

                      return (
                        <button
                          key={channel.id}
                          onClick={() => {
                            setCampaignData((prev) => ({
                              ...prev,
                              channels: {
                                ...prev.channels,
                                secondary: isSelected
                                  ? prev.channels.secondary.filter(
                                      (c) => c !== channel.id,
                                    )
                                  : [...prev.channels.secondary, channel.id],
                              },
                            }));
                          }}
                          className={`p-4 rounded-lg border-2 transition-all ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <div className="text-center">
                            {Icon ? (
                              <Icon className="w-6 h-6 mx-auto mb-2 text-[hsl(var(--gold))]" />
                            ) : (
                              <span className="text-2xl block mb-2">
                                {channel.icon}
                              </span>
                            )}
                            <div className="text-sm text-white">
                              {channel.label}
                            </div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 5: Budget & Schedule */}
          {currentStep === 5 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Calendar className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Set Budget & Schedule
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  {"Let's plan your campaign timeline and investment"}
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Budget Section */}
                <div className="space-y-4">
                  <h4 className="font-medium text-white">Campaign Budget</h4>

                  <div>
                    <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                      Total Budget
                    </label>
                    <div className="text-center mb-3">
                      <span className="text-3xl font-bold text-[hsl(var(--gold))]">
                        ${campaignData.budget.total.toLocaleString()}
                      </span>
                    </div>
                    <input
                      type="range"
                      min="500"
                      max="20000"
                      step="500"
                      value={campaignData.budget.total}
                      onChange={(e) => {
                        const total = parseInt(e.target.value);
                        setCampaignData((prev) => ({
                          ...prev,
                          budget: {
                            ...prev.budget,
                            total,
                            daily: Math.round(total / prev.budget.duration),
                          },
                        }));
                      }}
                      className="w-full"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                        Daily Budget
                      </label>
                      <div className="px-3 py-2 bg-[hsl(var(--onyx))] rounded-lg border border-[hsl(var(--carbon))]">
                        <span className="text-white">
                          ${campaignData.budget.daily}
                        </span>
                      </div>
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                        Duration (Days)
                      </label>
                      <input
                        type="number"
                        value={campaignData.budget.duration}
                        onChange={(e) => {
                          const duration = parseInt(e.target.value) || 1;
                          setCampaignData((prev) => ({
                            ...prev,
                            budget: {
                              ...prev.budget,
                              duration,
                              daily: Math.round(prev.budget.total / duration),
                            },
                          }));
                        }}
                        className="w-full px-3 py-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>

                {/* Schedule Section */}
                <div className="space-y-4">
                  <h4 className="font-medium text-white">Campaign Schedule</h4>

                  <div>
                    <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                      Start Date
                    </label>
                    <input
                      type="date"
                      value={campaignData.schedule.startDate}
                      onChange={(e) => {
                        setCampaignData((prev) => ({
                          ...prev,
                          schedule: {
                            ...prev.schedule,
                            startDate: e.target.value,
                          },
                        }));
                      }}
                      className="w-full px-3 py-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs text-[hsl(var(--ivory))] opacity-70 mb-2">
                      End Date
                    </label>
                    <input
                      type="date"
                      value={campaignData.schedule.endDate}
                      onChange={(e) => {
                        setCampaignData((prev) => ({
                          ...prev,
                          schedule: {
                            ...prev.schedule,
                            endDate: e.target.value,
                          },
                        }));
                      }}
                      className="w-full px-3 py-2 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                    />
                  </div>

                  <div className="p-3 bg-gradient-to-br from-[hsl(var(--gold)/0.1)] to-[hsl(var(--champagne-gold)/0.1)] rounded-lg border border-[hsl(var(--gold)/0.3)]">
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={campaignData.schedule.optimal}
                        onChange={(e) => {
                          setCampaignData((prev) => ({
                            ...prev,
                            schedule: {
                              ...prev.schedule,
                              optimal: e.target.checked,
                            },
                          }));
                        }}
                        className="w-5 h-5"
                      />
                      <div>
                        <div className="text-sm font-medium text-white">
                          Optimize Delivery Times
                        </div>
                        <div className="text-xs text-[hsl(var(--ivory))] opacity-70">
                          AI will show ads when your audience is most active
                        </div>
                      </div>
                    </label>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 6: Review & Launch */}
          {currentStep === 6 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Rocket className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Review & Launch
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  {
                    "Everything looks great! Review your campaign before launching"
                  }
                </p>
              </div>

              <div className="space-y-4">
                <div className="p-4 bg-[hsl(var(--onyx))] rounded-lg border border-[hsl(var(--carbon))]">
                  <h4 className="font-medium text-white mb-3">
                    Campaign Summary
                  </h4>
                  <dl className="space-y-2">
                    <div className="flex justify-between">
                      <dt className="text-sm text-[hsl(var(--ivory))] opacity-70">
                        Name
                      </dt>
                      <dd className="text-sm text-white font-medium">
                        {campaignData.campaignName || "Untitled Campaign"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-[hsl(var(--ivory))] opacity-70">
                        Type
                      </dt>
                      <dd className="text-sm text-white font-medium capitalize">
                        {campaignData.campaignType.replace("-", " ")}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-[hsl(var(--ivory))] opacity-70">
                        Budget
                      </dt>
                      <dd className="text-sm text-white font-medium">
                        ${campaignData.budget.total.toLocaleString()}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-[hsl(var(--ivory))] opacity-70">
                        Duration
                      </dt>
                      <dd className="text-sm text-white font-medium">
                        {campaignData.budget.duration} days
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-[hsl(var(--ivory))] opacity-70">
                        Channels
                      </dt>
                      <dd className="text-sm text-white font-medium">
                        {campaignData.channels.primary.length +
                          campaignData.channels.secondary.length}{" "}
                        selected
                      </dd>
                    </div>
                  </dl>
                </div>

                <div className="p-4 bg-gradient-to-br from-green-500/10 to-emerald-500/10 rounded-lg border border-green-500/30">
                  <div className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" />
                    <div>
                      <div className="text-sm font-medium text-white mb-1">
                        {"Ready to Launch!"}
                      </div>
                      <div className="text-xs text-[hsl(var(--ivory))] opacity-80">
                        {
                          "Your campaign is optimized and ready. Click 'Launch Campaign' to go live!"
                        }
                      </div>
                    </div>
                  </div>
                </div>

                <div className="p-4 bg-[hsl(var(--onyx))] rounded-lg border border-[hsl(var(--carbon))]">
                  <div className="flex items-center gap-3">
                    <AlertCircle className="w-5 h-5 text-[hsl(var(--gold))]" />
                    <div className="text-sm text-[hsl(var(--ivory))] opacity-80">
                      {"You can edit your campaign anytime after launch"}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Navigation */}
          <div className="flex justify-between mt-8">
            {currentStep > 1 && (
              <GoldenButton
                variant="obsidian"
                onClick={handleBack}
                icon={<ChevronLeft className="w-4 h-4" />}
                iconPosition="left"
              >
                Back
              </GoldenButton>
            )}

            <div className="ml-auto">
              <GoldenButton
                variant="liquid-24k"
                onClick={handleNext}
                icon={
                  currentStep === totalSteps ? (
                    <Rocket className="w-4 h-4" />
                  ) : (
                    <ChevronRight className="w-4 h-4" />
                  )
                }
                iconPosition="right"
              >
                {currentStep === totalSteps ? "Launch Campaign" : "Continue"}
              </GoldenButton>
            </div>
          </div>
        </LuxuryCard>

        {/* Helpful Tips */}
        <div className="text-center mt-6 text-[hsl(var(--ivory))] opacity-60">
          {currentStep === 1 &&
            "Choose the goal that best matches your business objectives"}
          {currentStep === 2 &&
            "The more specific your audience, the better your results"}
          {currentStep === 3 &&
            "Mix different content formats for better engagement"}
          {currentStep === 4 &&
            "Start with fewer channels and expand as you learn"}
          {currentStep === 5 &&
            "You can always adjust budget and schedule later"}
          {currentStep === 6 &&
            "Your campaign will start after review by our AI system"}
        </div>
      </div>
    </div>
  );
}
