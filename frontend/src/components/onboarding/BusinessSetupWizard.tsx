"use client";

import { useState } from "react";
import {
  Building2,
  Target,
  Users,
  DollarSign,
  Rocket,
  ChevronRight,
  ChevronLeft,
  Check,
  Trophy,
  Sparkles,
  TrendingUp,
  Globe,
  MessageSquare,
  Shield,
  Star,
  Award,
  Briefcase,
} from "lucide-react";
import { GoldenButton } from "@/components/ui/golden-button";
import { LuxuryCard } from "@/components/ui/luxury-card";

interface BusinessSetupWizardProps {
  onComplete: (data: WizardData) => void;
  onSkip?: () => void;
}

export interface WizardData {
  companyName: string;
  industry: string;
  companySize: string;
  marketingGoals: string[];
  targetAudience: {
    ageRange: string;
    interests: string[];
    behaviors: string[];
  };
  budget: {
    monthly: number;
    channels: Record<string, number>;
  };
  connectedChannels: string[];
}

const industries = [
  { id: "legal", label: "Legal Services", icon: Briefcase },
  { id: "tech", label: "Technology", icon: Globe },
  { id: "healthcare", label: "Healthcare", icon: Shield },
  { id: "finance", label: "Financial Services", icon: DollarSign },
  { id: "retail", label: "Retail & E-commerce", icon: Building2 },
  { id: "other", label: "Other", icon: Star },
];

const companySizes = [
  { id: "solo", label: "1-10", description: "Solo or Small Team" },
  { id: "small", label: "11-50", description: "Growing Business" },
  { id: "medium", label: "51-200", description: "Mid-Market" },
  { id: "large", label: "200+", description: "Enterprise" },
];

const marketingGoals = [
  {
    id: "leads",
    label: "Generate More Leads",
    icon: Users,
    color: "text-blue-500",
  },
  {
    id: "brand",
    label: "Build Brand Awareness",
    icon: Trophy,
    color: "text-purple-500",
  },
  {
    id: "conversions",
    label: "Increase Conversions",
    icon: TrendingUp,
    color: "text-green-500",
  },
  {
    id: "engagement",
    label: "Boost Engagement",
    icon: MessageSquare,
    color: "text-pink-500",
  },
  {
    id: "retention",
    label: "Improve Retention",
    icon: Award,
    color: "text-yellow-500",
  },
  {
    id: "traffic",
    label: "Drive Website Traffic",
    icon: Globe,
    color: "text-indigo-500",
  },
];

const channels = [
  { id: "google", label: "Google Ads", icon: "🔍", recommended: true },
  {
    id: "facebook",
    label: "Facebook & Instagram",
    icon: "📘",
    recommended: true,
  },
  { id: "linkedin", label: "LinkedIn", icon: "💼", recommended: false },
  { id: "tiktok", label: "TikTok", icon: "🎵", recommended: false },
  { id: "email", label: "Email Marketing", icon: "✉️", recommended: true },
  { id: "seo", label: "SEO", icon: "🎯", recommended: true },
];

export default function BusinessSetupWizard({
  onComplete,
  onSkip,
}: BusinessSetupWizardProps) {
  const [currentStep, setCurrentStep] = useState(1);
  const [wizardData, setWizardData] = useState<WizardData>({
    companyName: "",
    industry: "",
    companySize: "",
    marketingGoals: [],
    targetAudience: {
      ageRange: "25-44",
      interests: [],
      behaviors: [],
    },
    budget: {
      monthly: 5000,
      channels: {
        google: 40,
        facebook: 30,
        linkedin: 15,
        other: 15,
      },
    },
    connectedChannels: [],
  });

  const totalSteps = 5;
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
    // Add celebration animation here
    onComplete(wizardData);
  };

  const updateData = (
    field: keyof WizardData,
    value:
      | string
      | string[]
      | WizardData["targetAudience"]
      | WizardData["budget"]
      | number,
  ) => {
    setWizardData((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const toggleGoal = (goalId: string) => {
    setWizardData((prev) => ({
      ...prev,
      marketingGoals: prev.marketingGoals.includes(goalId)
        ? prev.marketingGoals.filter((g) => g !== goalId)
        : [...prev.marketingGoals, goalId],
    }));
  };

  const toggleChannel = (channelId: string) => {
    setWizardData((prev) => ({
      ...prev,
      connectedChannels: prev.connectedChannels.includes(channelId)
        ? prev.connectedChannels.filter((c) => c !== channelId)
        : [...prev.connectedChannels, channelId],
    }));
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0f1420] via-[#192d5c] to-[#0f1420] p-6">
      <div className="max-w-4xl mx-auto">
        {/* Progress Bar */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-2xl font-heading text-white">
              Welcome to HODOS Marketing! 🚀
            </h2>
            {onSkip && (
              <button
                onClick={onSkip}
                className="text-[hsl(var(--ivory))] opacity-60 hover:opacity-100 transition-opacity"
              >
                Skip Setup
              </button>
            )}
          </div>
          <div className="w-full h-2 bg-[hsl(var(--onyx))] rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="flex justify-between mt-2">
            {[1, 2, 3, 4, 5].map((step) => (
              <div
                key={step}
                className={`text-sm ${
                  step <= currentStep
                    ? "text-[hsl(var(--gold))]"
                    : "text-[hsl(var(--ivory))] opacity-40"
                }`}
              >
                Step {step}
              </div>
            ))}
          </div>
        </div>

        {/* Wizard Content */}
        <LuxuryCard variant="floating" glow="gold" className="p-8">
          {/* Step 1: Company Info */}
          {currentStep === 1 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Building2 className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  {"Let's Get Started!"}
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  Tell us about your business so we can personalize your
                  experience
                </p>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-2">
                    Company Name
                  </label>
                  <input
                    type="text"
                    value={wizardData.companyName}
                    onChange={(e) => updateData("companyName", e.target.value)}
                    className="w-full px-4 py-3 rounded-lg bg-[hsl(var(--onyx))] border border-[hsl(var(--carbon))] text-white focus:border-[hsl(var(--gold))] focus:outline-none"
                    placeholder="Enter your company name"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-2">
                    Industry
                  </label>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                    {industries.map((industry) => {
                      const Icon = industry.icon;
                      return (
                        <button
                          key={industry.id}
                          onClick={() => updateData("industry", industry.id)}
                          className={`p-4 rounded-lg border-2 transition-all ${
                            wizardData.industry === industry.id
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <Icon className="w-8 h-8 mx-auto mb-2 text-[hsl(var(--gold))]" />
                          <div className="text-sm text-white">
                            {industry.label}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-2">
                    Company Size
                  </label>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {companySizes.map((size) => (
                      <button
                        key={size.id}
                        onClick={() => updateData("companySize", size.id)}
                        className={`p-4 rounded-lg border-2 transition-all ${
                          wizardData.companySize === size.id
                            ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                            : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                        }`}
                      >
                        <div className="text-2xl font-bold text-[hsl(var(--gold))]">
                          {size.label}
                        </div>
                        <div className="text-xs text-[hsl(var(--ivory))] opacity-60">
                          {size.description}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 2: Marketing Goals */}
          {currentStep === 2 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Target className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  What Are Your Marketing Goals?
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  {"Select all that apply - we'll help you achieve them!"}
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {marketingGoals.map((goal) => {
                  const Icon = goal.icon;
                  const isSelected = wizardData.marketingGoals.includes(
                    goal.id,
                  );

                  return (
                    <button
                      key={goal.id}
                      onClick={() => toggleGoal(goal.id)}
                      className={`p-6 rounded-xl border-2 transition-all flex items-center gap-4 ${
                        isSelected
                          ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)] scale-105"
                          : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                      }`}
                    >
                      <div
                        className={`p-3 rounded-lg bg-gradient-to-br from-[hsl(var(--onyx))] to-[hsl(var(--carbon))]`}
                      >
                        <Icon className={`w-8 h-8 ${goal.color}`} />
                      </div>
                      <div className="flex-1 text-left">
                        <div className="font-medium text-white">
                          {goal.label}
                        </div>
                        {isSelected && (
                          <div className="text-xs text-[hsl(var(--gold))] mt-1">
                            Selected ✓
                          </div>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>

              {wizardData.marketingGoals.length > 0 && (
                <div className="text-center text-sm text-[hsl(var(--gold))]">
                  {`Great! You've selected ${wizardData.marketingGoals.length} goal`}
                  {wizardData.marketingGoals.length > 1 ? "s" : ""}
                </div>
              )}
            </div>
          )}

          {/* Step 3: Target Audience */}
          {currentStep === 3 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Users className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  {"Who's Your Target Audience?"}
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  Help us understand who you want to reach
                </p>
              </div>

              <div className="space-y-6">
                {/* Age Range Slider */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Age Range:{" "}
                    <span className="text-[hsl(var(--gold))]">
                      {wizardData.targetAudience.ageRange}
                    </span>
                  </label>
                  <div className="flex gap-3">
                    {["18-24", "25-34", "35-44", "45-54", "55-64", "65+"].map(
                      (range) => (
                        <button
                          key={range}
                          onClick={() =>
                            setWizardData((prev) => ({
                              ...prev,
                              targetAudience: {
                                ...prev.targetAudience,
                                ageRange: range,
                              },
                            }))
                          }
                          className={`flex-1 py-2 px-3 rounded-lg border-2 transition-all ${
                            wizardData.targetAudience.ageRange === range
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <div className="text-sm text-white">{range}</div>
                        </button>
                      ),
                    )}
                  </div>
                </div>

                {/* Interests */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Interests (Select Multiple)
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {[
                      "Technology",
                      "Finance",
                      "Health",
                      "Travel",
                      "Fashion",
                      "Sports",
                      "Entertainment",
                      "Education",
                      "Food",
                      "Business",
                    ].map((interest) => {
                      const isSelected =
                        wizardData.targetAudience.interests.includes(interest);
                      return (
                        <button
                          key={interest}
                          onClick={() => {
                            setWizardData((prev) => ({
                              ...prev,
                              targetAudience: {
                                ...prev.targetAudience,
                                interests: isSelected
                                  ? prev.targetAudience.interests.filter(
                                      (i) => i !== interest,
                                    )
                                  : [
                                      ...prev.targetAudience.interests,
                                      interest,
                                    ],
                              },
                            }));
                          }}
                          className={`px-4 py-2 rounded-full border-2 transition-all ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)] text-[hsl(var(--gold))]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] text-white hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          {interest}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Behaviors */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Shopping Behavior
                  </label>
                  <div className="grid grid-cols-2 gap-3">
                    {[
                      { id: "online", label: "Online Shoppers", icon: "🛒" },
                      { id: "mobile", label: "Mobile Users", icon: "📱" },
                      {
                        id: "social",
                        label: "Social Media Active",
                        icon: "💬",
                      },
                      { id: "premium", label: "Premium Buyers", icon: "💎" },
                    ].map((behavior) => {
                      const isSelected =
                        wizardData.targetAudience.behaviors.includes(
                          behavior.id,
                        );
                      return (
                        <button
                          key={behavior.id}
                          onClick={() => {
                            setWizardData((prev) => ({
                              ...prev,
                              targetAudience: {
                                ...prev.targetAudience,
                                behaviors: isSelected
                                  ? prev.targetAudience.behaviors.filter(
                                      (b) => b !== behavior.id,
                                    )
                                  : [
                                      ...prev.targetAudience.behaviors,
                                      behavior.id,
                                    ],
                              },
                            }));
                          }}
                          className={`p-4 rounded-lg border-2 transition-all flex items-center gap-3 ${
                            isSelected
                              ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                              : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                          }`}
                        >
                          <span className="text-2xl">{behavior.icon}</span>
                          <span className="text-white">{behavior.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 4: Budget */}
          {currentStep === 4 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <DollarSign className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Set Your Marketing Budget
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  {"We'll help you allocate it wisely across channels"}
                </p>
              </div>

              <div className="space-y-6">
                {/* Monthly Budget Slider */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Monthly Marketing Budget
                  </label>
                  <div className="text-center mb-4">
                    <span className="text-5xl font-bold text-[hsl(var(--gold))]">
                      ${wizardData.budget.monthly.toLocaleString()}
                    </span>
                    <span className="text-[hsl(var(--ivory))] opacity-60 ml-2">
                      / month
                    </span>
                  </div>
                  <input
                    type="range"
                    min="1000"
                    max="50000"
                    step="1000"
                    value={wizardData.budget.monthly}
                    onChange={(e) =>
                      setWizardData((prev) => ({
                        ...prev,
                        budget: {
                          ...prev.budget,
                          monthly: parseInt(e.target.value),
                        },
                      }))
                    }
                    className="w-full"
                  />
                  <div className="flex justify-between text-sm text-[hsl(var(--ivory))] opacity-60 mt-2">
                    <span>$1,000</span>
                    <span>$50,000</span>
                  </div>
                </div>

                {/* Budget Allocation */}
                <div>
                  <label className="block text-sm font-medium text-[hsl(var(--ivory))] mb-3">
                    Recommended Channel Allocation
                  </label>
                  <div className="space-y-3">
                    {Object.entries(wizardData.budget.channels).map(
                      ([channel, percentage]) => (
                        <div key={channel}>
                          <div className="flex justify-between mb-1">
                            <span className="text-white capitalize">
                              {channel} Ads
                            </span>
                            <span className="text-[hsl(var(--gold))]">
                              {percentage}% ($
                              {Math.round(
                                (wizardData.budget.monthly * percentage) / 100,
                              ).toLocaleString()}
                              )
                            </span>
                          </div>
                          <div className="w-full h-3 bg-[hsl(var(--onyx))] rounded-full overflow-hidden">
                            <div
                              className="h-full bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))]"
                              style={{ width: `${percentage}%` }}
                            />
                          </div>
                        </div>
                      ),
                    )}
                  </div>
                </div>

                <div className="p-4 bg-[hsl(var(--onyx))] rounded-lg border border-[hsl(var(--gold)/0.2)]">
                  <div className="flex items-start gap-3">
                    <Sparkles className="w-5 h-5 text-[hsl(var(--gold))] flex-shrink-0 mt-0.5" />
                    <div>
                      <div className="text-sm font-medium text-white mb-1">
                        AI Recommendation
                      </div>
                      <div className="text-xs text-[hsl(var(--ivory))] opacity-80">
                        {
                          "Based on your industry and goals, we've optimized your budget allocation for maximum ROI"
                        }
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 5: Connect Channels */}
          {currentStep === 5 && (
            <div className="space-y-6">
              <div className="text-center mb-8">
                <Rocket className="w-16 h-16 text-[hsl(var(--gold))] mx-auto mb-4" />
                <h3 className="text-3xl font-heading text-white mb-2">
                  Connect Your Marketing Channels
                </h3>
                <p className="text-[hsl(var(--ivory))] opacity-80">
                  Select the platforms you want to start with (you can add more
                  later)
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {channels.map((channel) => {
                  const isSelected = wizardData.connectedChannels.includes(
                    channel.id,
                  );

                  return (
                    <button
                      key={channel.id}
                      onClick={() => toggleChannel(channel.id)}
                      className={`p-6 rounded-xl border-2 transition-all relative ${
                        isSelected
                          ? "border-[hsl(var(--gold))] bg-[hsl(var(--gold)/0.1)]"
                          : "border-[hsl(var(--carbon))] bg-[hsl(var(--onyx))] hover:border-[hsl(var(--gold)/0.5)]"
                      }`}
                    >
                      {channel.recommended && (
                        <div className="absolute top-2 right-2 px-2 py-1 bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] text-[hsl(var(--obsidian))] text-xs font-bold rounded-full">
                          RECOMMENDED
                        </div>
                      )}

                      <div className="flex items-center gap-4">
                        <div className="text-4xl">{channel.icon}</div>
                        <div className="flex-1 text-left">
                          <div className="font-medium text-white text-lg">
                            {channel.label}
                          </div>
                          {isSelected && (
                            <div className="text-sm text-[hsl(var(--gold))] mt-1 flex items-center gap-1">
                              <Check className="w-4 h-4" />
                              Ready to connect
                            </div>
                          )}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>

              {wizardData.connectedChannels.length > 0 && (
                <div className="text-center">
                  <div className="text-sm text-[hsl(var(--gold))] mb-2">
                    Perfect! {wizardData.connectedChannels.length} channel
                    {wizardData.connectedChannels.length > 1 ? "s" : ""}{" "}
                    selected
                  </div>
                  <div className="text-xs text-[hsl(var(--ivory))] opacity-60">
                    {"We'll guide you through connecting each one after setup"}
                  </div>
                </div>
              )}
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
                {currentStep === totalSteps ? "Launch Platform" : "Continue"}
              </GoldenButton>
            </div>
          </div>
        </LuxuryCard>

        {/* Step Indicator Text */}
        <div className="text-center mt-6 text-[hsl(var(--ivory))] opacity-60">
          {currentStep === 1 &&
            "Just a few quick questions to personalize your experience"}
          {currentStep === 2 &&
            "Select multiple goals - we'll help you achieve them all"}
          {currentStep === 3 &&
            "Understanding your audience helps us optimize your campaigns"}
          {currentStep === 4 && "Don't worry, you can adjust this anytime"}
          {currentStep === 5 &&
            "Almost there! Select at least one channel to get started"}
        </div>
      </div>
    </div>
  );
}
