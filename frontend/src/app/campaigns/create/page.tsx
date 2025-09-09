"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  Target,
  Users,
  Calendar,
  DollarSign,
  Globe,
  Mail,
  MessageSquare,
  Search,
  Video,
  Smartphone,
  Monitor,
  Check,
  X,
  Upload,
  Sparkles,
  ChevronDown,
  Info,
  AlertCircle,
  Zap,
  Clock,
  TrendingUp,
  Eye,
  MousePointer,
  ShoppingCart,
  UserPlus,
  FileText,
  BarChart3,
  Save
} from "lucide-react";

interface CampaignFormData {
  name: string;
  objective: string;
  channels: string[];
  audience: {
    ageRange: [number, number];
    locations: string[];
    interests: string[];
    behaviors: string[];
  };
  budget: {
    total: number;
    daily: number;
    type: "daily" | "lifetime";
  };
  schedule: {
    startDate: string;
    endDate: string;
    timezone: string;
  };
  creative: {
    headline: string;
    description: string;
    callToAction: string;
    images: File[];
  };
}

export default function CreateCampaignPage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(1);
  const [isSubmitting, setIsSubmitting] = useState(false);
  
  const [formData, setFormData] = useState<CampaignFormData>({
    name: "",
    objective: "",
    channels: [],
    audience: {
      ageRange: [18, 65],
      locations: [],
      interests: [],
      behaviors: []
    },
    budget: {
      total: 1000,
      daily: 50,
      type: "daily"
    },
    schedule: {
      startDate: new Date().toISOString().split('T')[0],
      endDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      timezone: "America/New_York"
    },
    creative: {
      headline: "",
      description: "",
      callToAction: "Learn More",
      images: []
    }
  });

  const objectives = [
    { id: "awareness", name: "Brand Awareness", icon: Eye, description: "Increase visibility and reach", color: "blue" },
    { id: "traffic", name: "Website Traffic", icon: MousePointer, description: "Drive visitors to your site", color: "indigo" },
    { id: "engagement", name: "Engagement", icon: MessageSquare, description: "Boost interactions and shares", color: "purple" },
    { id: "leads", name: "Lead Generation", icon: UserPlus, description: "Collect contact information", color: "emerald" },
    { id: "sales", name: "Sales", icon: ShoppingCart, description: "Drive purchases and revenue", color: "green" },
    { id: "app", name: "App Promotion", icon: Smartphone, description: "Increase app installs", color: "amber" }
  ];

  const channels = [
    { id: "google", name: "Google Ads", icon: Search, color: "red", available: true },
    { id: "facebook", name: "Facebook", icon: Users, color: "blue", available: true },
    { id: "instagram", name: "Instagram", icon: Globe, color: "purple", available: true },
    { id: "linkedin", name: "LinkedIn", icon: Smartphone, color: "indigo", available: true },
    { id: "twitter", name: "Twitter", icon: MessageSquare, color: "sky", available: true },
    { id: "youtube", name: "YouTube", icon: Video, color: "red", available: true },
    { id: "email", name: "Email", icon: Mail, color: "green", available: true },
    { id: "display", name: "Display", icon: Monitor, color: "amber", available: true }
  ];

  const steps = [
    { number: 1, name: "Campaign Basics", icon: FileText },
    { number: 2, name: "Channels", icon: Globe },
    { number: 3, name: "Audience", icon: Users },
    { number: 4, name: "Budget & Schedule", icon: Calendar },
    { number: 5, name: "Creative", icon: Sparkles },
    { number: 6, name: "Review", icon: Check }
  ];

  const handleNext = () => {
    if (currentStep < steps.length) {
      setCurrentStep(currentStep + 1);
    }
  };

  const handlePrevious = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1);
    }
  };

  const handleSubmit = async () => {
    setIsSubmitting(true);
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 2000));
    router.push("/dashboard?campaign=created");
  };

  const getStepIcon = (step: typeof steps[0], index: number) => {
    const Icon = step.icon;
    const isCompleted = index < currentStep - 1;
    const isCurrent = index === currentStep - 1;
    
    return (
      <div className={`
        relative flex items-center justify-center w-10 h-10 rounded-full transition-all duration-300
        ${isCompleted ? 'bg-emerald-500 text-white shadow-lg' : ''}
        ${isCurrent ? 'bg-slate-900 text-white shadow-xl scale-110' : ''}
        ${!isCompleted && !isCurrent ? 'bg-slate-200 text-slate-500' : ''}
      `}>
        {isCompleted ? (
          <Check className="w-5 h-5" />
        ) : (
          <Icon className="w-5 h-5" />
        )}
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-50/50">
      {/* Header */}
      <header className="sticky top-0 z-30 bg-white/70 backdrop-blur-xl border-b border-slate-200/50">
        <div className="flex items-center justify-between h-16 px-6">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/dashboard")}
              className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>
            <div>
              <h1 className="text-xl font-bold text-slate-900">Create New Campaign</h1>
              <p className="text-xs text-slate-500">Launch your next marketing initiative</p>
            </div>
          </div>
          
          <div className="flex items-center gap-3">
            <button className="px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
              Save Draft
            </button>
            <button className="px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
              Cancel
            </button>
          </div>
        </div>
      </header>

      {/* Progress Steps */}
      <div className="bg-white border-b border-slate-200/50">
        <div className="max-w-5xl mx-auto px-6 py-6">
          <div className="flex items-center justify-between">
            {steps.map((step, index) => (
              <div key={step.number} className="flex items-center">
                <div className="flex flex-col items-center">
                  {getStepIcon(step, index)}
                  <span className={`
                    mt-2 text-xs font-medium
                    ${index === currentStep - 1 ? 'text-slate-900' : 'text-slate-500'}
                  `}>
                    {step.name}
                  </span>
                </div>
                {index < steps.length - 1 && (
                  <div className={`
                    w-full h-0.5 mx-4 transition-all duration-300
                    ${index < currentStep - 1 ? 'bg-emerald-500' : 'bg-slate-200'}
                  `} style={{ width: '100px' }} />
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-5xl mx-auto px-6 py-8">
        <div className="bg-white rounded-2xl border border-slate-200/50 shadow-xl p-8">
          
          {/* Step 1: Campaign Basics */}
          {currentStep === 1 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 mb-2">Let's start with the basics</h2>
                <p className="text-slate-600">What do you want to achieve with this campaign?</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Campaign Name
                </label>
                <input
                  type="text"
                  placeholder="e.g., Summer Sale 2024"
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                />
                <p className="mt-1 text-xs text-slate-500">Choose a name that helps you identify this campaign</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-4">
                  Campaign Objective
                </label>
                <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
                  {objectives.map((objective) => {
                    const Icon = objective.icon;
                    const isSelected = formData.objective === objective.id;
                    return (
                      <button
                        key={objective.id}
                        onClick={() => setFormData({ ...formData, objective: objective.id })}
                        className={`
                          relative p-4 rounded-xl border-2 transition-all duration-200 text-left
                          ${isSelected 
                            ? 'border-slate-900 bg-slate-50 shadow-lg' 
                            : 'border-slate-200 hover:border-slate-300 hover:shadow-md'
                          }
                        `}
                      >
                        {isSelected && (
                          <div className="absolute top-2 right-2">
                            <Check className="w-5 h-5 text-slate-900" />
                          </div>
                        )}
                        <div className={`
                          w-12 h-12 rounded-lg flex items-center justify-center mb-3
                          ${objective.color === 'blue' ? 'bg-blue-100' : ''}
                          ${objective.color === 'indigo' ? 'bg-indigo-100' : ''}
                          ${objective.color === 'purple' ? 'bg-purple-100' : ''}
                          ${objective.color === 'emerald' ? 'bg-emerald-100' : ''}
                          ${objective.color === 'green' ? 'bg-green-100' : ''}
                          ${objective.color === 'amber' ? 'bg-amber-100' : ''}
                        `}>
                          <Icon className={`
                            w-6 h-6
                            ${objective.color === 'blue' ? 'text-blue-600' : ''}
                            ${objective.color === 'indigo' ? 'text-indigo-600' : ''}
                            ${objective.color === 'purple' ? 'text-purple-600' : ''}
                            ${objective.color === 'emerald' ? 'text-emerald-600' : ''}
                            ${objective.color === 'green' ? 'text-green-600' : ''}
                            ${objective.color === 'amber' ? 'text-amber-600' : ''}
                          `} />
                        </div>
                        <h3 className="font-semibold text-slate-900 mb-1">{objective.name}</h3>
                        <p className="text-xs text-slate-500">{objective.description}</p>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* Step 2: Channels */}
          {currentStep === 2 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 mb-2">Where should we advertise?</h2>
                <p className="text-slate-600">Select the channels where your audience is most active</p>
              </div>

              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {channels.map((channel) => {
                  const Icon = channel.icon;
                  const isSelected = formData.channels.includes(channel.id);
                  return (
                    <button
                      key={channel.id}
                      onClick={() => {
                        if (isSelected) {
                          setFormData({
                            ...formData,
                            channels: formData.channels.filter(c => c !== channel.id)
                          });
                        } else {
                          setFormData({
                            ...formData,
                            channels: [...formData.channels, channel.id]
                          });
                        }
                      }}
                      className={`
                        relative p-4 rounded-xl border-2 transition-all duration-200
                        ${isSelected 
                          ? 'border-slate-900 bg-slate-50 shadow-lg' 
                          : 'border-slate-200 hover:border-slate-300 hover:shadow-md'
                        }
                      `}
                    >
                      {isSelected && (
                        <div className="absolute top-2 right-2">
                          <Check className="w-4 h-4 text-slate-900" />
                        </div>
                      )}
                      <Icon className="w-8 h-8 mb-2 text-slate-700" />
                      <p className="text-sm font-medium text-slate-900">{channel.name}</p>
                    </button>
                  );
                })}
              </div>

              {formData.channels.length > 0 && (
                <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl">
                  <div className="flex items-start gap-3">
                    <Info className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-blue-900">Multi-channel campaign activated</p>
                      <p className="text-xs text-blue-700 mt-1">
                        We'll optimize your budget across {formData.channels.length} channels for maximum impact
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Step 3: Audience */}
          {currentStep === 3 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 mb-2">Who's your target audience?</h2>
                <p className="text-slate-600">Define the people most likely to be interested in your offer</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-3">
                  Age Range
                </label>
                <div className="flex items-center gap-4">
                  <input
                    type="number"
                    min="13"
                    max="100"
                    value={formData.audience.ageRange[0]}
                    onChange={(e) => setFormData({
                      ...formData,
                      audience: {
                        ...formData.audience,
                        ageRange: [parseInt(e.target.value), formData.audience.ageRange[1]]
                      }
                    })}
                    className="w-24 px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-slate-900/10"
                  />
                  <span className="text-slate-500">to</span>
                  <input
                    type="number"
                    min="13"
                    max="100"
                    value={formData.audience.ageRange[1]}
                    onChange={(e) => setFormData({
                      ...formData,
                      audience: {
                        ...formData.audience,
                        ageRange: [formData.audience.ageRange[0], parseInt(e.target.value)]
                      }
                    })}
                    className="w-24 px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-slate-900/10"
                  />
                  <span className="text-sm text-slate-600">years old</span>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-3">
                  Locations
                </label>
                <input
                  type="text"
                  placeholder="e.g., United States, Canada, United Kingdom"
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                />
                <p className="mt-1 text-xs text-slate-500">Enter countries, states, or cities separated by commas</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-3">
                  Interests
                </label>
                <div className="flex flex-wrap gap-2">
                  {['Technology', 'Fashion', 'Sports', 'Travel', 'Food', 'Music', 'Gaming', 'Fitness'].map((interest) => (
                    <button
                      key={interest}
                      onClick={() => {
                        const interests = formData.audience.interests;
                        if (interests.includes(interest)) {
                          setFormData({
                            ...formData,
                            audience: {
                              ...formData.audience,
                              interests: interests.filter(i => i !== interest)
                            }
                          });
                        } else {
                          setFormData({
                            ...formData,
                            audience: {
                              ...formData.audience,
                              interests: [...interests, interest]
                            }
                          });
                        }
                      }}
                      className={`
                        px-4 py-2 rounded-full text-sm font-medium transition-all
                        ${formData.audience.interests.includes(interest)
                          ? 'bg-slate-900 text-white'
                          : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                        }
                      `}
                    >
                      {interest}
                    </button>
                  ))}
                </div>
              </div>

              <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl">
                <div className="flex items-center justify-between">
                  <div className="flex items-start gap-3">
                    <TrendingUp className="w-5 h-5 text-emerald-600 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-emerald-900">Estimated Reach</p>
                      <p className="text-xs text-emerald-700 mt-1">
                        Your audience settings could reach approximately
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-2xl font-bold text-emerald-900">2.4M</p>
                    <p className="text-xs text-emerald-700">people</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Step 4: Budget & Schedule */}
          {currentStep === 4 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 mb-2">Set your budget and schedule</h2>
                <p className="text-slate-600">Control how much you spend and when your ads run</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-3">
                  Budget Type
                </label>
                <div className="grid grid-cols-2 gap-4">
                  <button
                    onClick={() => setFormData({
                      ...formData,
                      budget: { ...formData.budget, type: 'daily' }
                    })}
                    className={`
                      p-4 rounded-xl border-2 transition-all
                      ${formData.budget.type === 'daily'
                        ? 'border-slate-900 bg-slate-50'
                        : 'border-slate-200 hover:border-slate-300'
                      }
                    `}
                  >
                    <Clock className="w-6 h-6 text-slate-700 mb-2" />
                    <p className="font-medium text-slate-900">Daily Budget</p>
                    <p className="text-xs text-slate-500 mt-1">Spend up to a certain amount each day</p>
                  </button>
                  
                  <button
                    onClick={() => setFormData({
                      ...formData,
                      budget: { ...formData.budget, type: 'lifetime' }
                    })}
                    className={`
                      p-4 rounded-xl border-2 transition-all
                      ${formData.budget.type === 'lifetime'
                        ? 'border-slate-900 bg-slate-50'
                        : 'border-slate-200 hover:border-slate-300'
                      }
                    `}
                  >
                    <Calendar className="w-6 h-6 text-slate-700 mb-2" />
                    <p className="font-medium text-slate-900">Lifetime Budget</p>
                    <p className="text-xs text-slate-500 mt-1">Spend up to a total amount over time</p>
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  {formData.budget.type === 'daily' ? 'Daily Budget' : 'Total Budget'}
                </label>
                <div className="relative">
                  <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type="number"
                    value={formData.budget.type === 'daily' ? formData.budget.daily : formData.budget.total}
                    onChange={(e) => setFormData({
                      ...formData,
                      budget: {
                        ...formData.budget,
                        [formData.budget.type === 'daily' ? 'daily' : 'total']: parseInt(e.target.value)
                      }
                    })}
                    className="w-full pl-10 pr-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-2">
                    Start Date
                  </label>
                  <input
                    type="date"
                    value={formData.schedule.startDate}
                    onChange={(e) => setFormData({
                      ...formData,
                      schedule: { ...formData.schedule, startDate: e.target.value }
                    })}
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-2">
                    End Date
                  </label>
                  <input
                    type="date"
                    value={formData.schedule.endDate}
                    onChange={(e) => setFormData({
                      ...formData,
                      schedule: { ...formData.schedule, endDate: e.target.value }
                    })}
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Step 5: Creative */}
          {currentStep === 5 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 mb-2">Create your ad</h2>
                <p className="text-slate-600">Write compelling copy that captures attention</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Headline
                </label>
                <input
                  type="text"
                  placeholder="e.g., Get 50% Off Summer Collection"
                  maxLength={60}
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  value={formData.creative.headline}
                  onChange={(e) => setFormData({
                    ...formData,
                    creative: { ...formData.creative, headline: e.target.value }
                  })}
                />
                <p className="mt-1 text-xs text-slate-500">{formData.creative.headline.length}/60 characters</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Description
                </label>
                <textarea
                  placeholder="e.g., Shop our exclusive summer collection with styles for every occasion. Limited time offer!"
                  maxLength={150}
                  rows={3}
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all resize-none"
                  value={formData.creative.description}
                  onChange={(e) => setFormData({
                    ...formData,
                    creative: { ...formData.creative, description: e.target.value }
                  })}
                />
                <p className="mt-1 text-xs text-slate-500">{formData.creative.description.length}/150 characters</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Call to Action
                </label>
                <select
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-slate-900/10 focus:bg-white transition-all"
                  value={formData.creative.callToAction}
                  onChange={(e) => setFormData({
                    ...formData,
                    creative: { ...formData.creative, callToAction: e.target.value }
                  })}
                >
                  <option value="Learn More">Learn More</option>
                  <option value="Shop Now">Shop Now</option>
                  <option value="Sign Up">Sign Up</option>
                  <option value="Get Offer">Get Offer</option>
                  <option value="Download">Download</option>
                  <option value="Contact Us">Contact Us</option>
                  <option value="Book Now">Book Now</option>
                  <option value="Get Started">Get Started</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Images
                </label>
                <div className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center hover:border-slate-400 transition-colors cursor-pointer">
                  <Upload className="w-12 h-12 text-slate-400 mx-auto mb-4" />
                  <p className="text-sm font-medium text-slate-900">Drop images here or click to upload</p>
                  <p className="text-xs text-slate-500 mt-1">PNG, JPG up to 10MB</p>
                </div>
              </div>
            </div>
          )}

          {/* Step 6: Review */}
          {currentStep === 6 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 mb-2">Review your campaign</h2>
                <p className="text-slate-600">Make sure everything looks good before launching</p>
              </div>

              <div className="space-y-4">
                <div className="p-4 bg-slate-50 rounded-xl">
                  <h3 className="text-sm font-semibold text-slate-700 mb-3">Campaign Details</h3>
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Name</span>
                      <span className="font-medium text-slate-900">{formData.name || "Untitled Campaign"}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Objective</span>
                      <span className="font-medium text-slate-900">
                        {objectives.find(o => o.id === formData.objective)?.name || "Not selected"}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Channels</span>
                      <span className="font-medium text-slate-900">{formData.channels.length} selected</span>
                    </div>
                  </div>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl">
                  <h3 className="text-sm font-semibold text-slate-700 mb-3">Budget & Schedule</h3>
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Budget Type</span>
                      <span className="font-medium text-slate-900 capitalize">{formData.budget.type}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Amount</span>
                      <span className="font-medium text-slate-900">
                        ${formData.budget.type === 'daily' ? formData.budget.daily : formData.budget.total}
                        {formData.budget.type === 'daily' && '/day'}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Duration</span>
                      <span className="font-medium text-slate-900">
                        {formData.schedule.startDate} to {formData.schedule.endDate}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl">
                  <div className="flex items-start gap-3">
                    <CheckCircle className="w-5 h-5 text-emerald-600 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-emerald-900">Ready to launch!</p>
                      <p className="text-xs text-emerald-700 mt-1">
                        Your campaign will start running once approved, typically within 30 minutes
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Navigation Buttons */}
          <div className="flex justify-between mt-8 pt-8 border-t border-slate-200">
            <button
              onClick={handlePrevious}
              disabled={currentStep === 1}
              className={`
                flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all
                ${currentStep === 1
                  ? 'bg-slate-100 text-slate-400 cursor-not-allowed'
                  : 'bg-white border border-slate-300 text-slate-700 hover:bg-slate-50'
                }
              `}
            >
              <ArrowLeft className="w-4 h-4" />
              Previous
            </button>

            {currentStep < 6 ? (
              <button
                onClick={handleNext}
                className="flex items-center gap-2 px-6 py-3 bg-slate-900 text-white rounded-xl font-medium hover:bg-slate-800 transition-colors"
              >
                Next
                <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={handleSubmit}
                disabled={isSubmitting}
                className="flex items-center gap-2 px-6 py-3 bg-emerald-600 text-white rounded-xl font-medium hover:bg-emerald-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isSubmitting ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    Launching...
                  </>
                ) : (
                  <>
                    <Rocket className="w-4 h-4" />
                    Launch Campaign
                  </>
                )}
              </button>
            )}
          </div>
        </div>

        {/* AI Assistant */}
        <div className="mt-8 bg-gradient-to-br from-slate-900 to-slate-800 rounded-2xl p-6 text-white relative overflow-hidden">
          <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/20 rounded-full blur-3xl" />
          <div className="relative">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 bg-white/20 backdrop-blur rounded-lg flex items-center justify-center">
                <Sparkles className="w-5 h-5" />
              </div>
              <h3 className="text-lg font-bold">AI Campaign Assistant</h3>
            </div>
            <p className="text-sm text-slate-200 mb-4">
              Based on your settings, we recommend focusing on mobile users during evening hours (6-10 PM) when engagement rates are highest for your target demographic.
            </p>
            <button className="px-4 py-2 bg-white/20 hover:bg-white/30 backdrop-blur rounded-lg text-sm font-semibold transition-colors">
              Get More Recommendations
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}