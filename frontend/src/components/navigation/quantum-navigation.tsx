"use client";

/**
 * HODOS Quantum Navigation - Revolutionary Intelligent Navigation System
 *
 * Features:
 * - Functional grouping with spatial awareness
 * - AI-powered predictive suggestions
 * - Voice-controlled navigation
 * - Wizard/Expert mode adaptation
 * - Holographic visual effects
 * - Neural interface micro-interactions
 * - 3D spatial positioning
 */

import React, {
  useState,
  useEffect,
  useCallback,
  useRef,
  useMemo,
} from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Home,
  LayoutDashboard,
  Bot,
  BarChart3,
  Settings,
  Search,
  Bell,
  Menu,
  X,
  Megaphone,
  Target,
  FileText,
  Users,
  Crown,
  Lightbulb,
  Brain,
  TrendingUp,
  Shield,
  Palette,
  Monitor,
  ChevronDown,
  ChevronRight,
  Sparkles,
  Headphones,
} from "lucide-react";

import {
  useMode,
  useAdaptiveTokens,
  useAISuggestions,
  useVoiceControl,
} from "@/contexts/mode-context";
import {
  quantumColors,
  holographicEffects,
  neuralAnimations,
} from "@/lib/design-tokens";

// === NAVIGATION DATA STRUCTURE ===

interface NavigationItem {
  id: string;
  href: string;
  label: string;
  icon: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  description: string;
  badge?: string;
  priority: number; // Higher = more likely to be suggested
  frequency: number; // Usage frequency for AI predictions
  keywords: string[]; // For voice and search
  requiredMode?: "wizard" | "expert"; // Only show in specific modes
}

interface NavigationGroup {
  id: string;
  label: string;
  icon: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  color: string;
  depth: number; // 3D positioning depth
  items: NavigationItem[];
  collapsed?: boolean;
}

const navigationGroups: NavigationGroup[] = [
  {
    id: "core",
    label: "Core Platform",
    icon: Crown,
    color: quantumColors.neural.primary,
    depth: 0,
    items: [
      {
        id: "home",
        href: "/",
        label: "Home",
        icon: Home,
        description: "Welcome dashboard",
        priority: 10,
        frequency: 95,
        keywords: ["home", "main", "start", "welcome"],
      },
      {
        id: "dashboard",
        href: "/dashboard",
        label: "Dashboard",
        icon: LayoutDashboard,
        description: "Command center",
        badge: "Live",
        priority: 10,
        frequency: 90,
        keywords: ["dashboard", "overview", "main", "center"],
      },
    ],
  },
  {
    id: "ai-engine",
    label: "AI Engine",
    icon: Brain,
    color: quantumColors.quantum.superposition,
    depth: 0.5,
    items: [
      {
        id: "agents",
        href: "/agents",
        label: "AI Agents",
        icon: Bot,
        description: "65 neural agents",
        badge: "65",
        priority: 9,
        frequency: 85,
        keywords: ["agents", "ai", "bots", "neural", "artificial intelligence"],
      },
      {
        id: "studio",
        href: "/studio",
        label: "AI Studio",
        icon: Sparkles,
        description: "Create & train AI",
        priority: 8,
        frequency: 60,
        keywords: ["studio", "create", "train", "build", "ai"],
      },
    ],
  },
  {
    id: "marketing",
    label: "Marketing Suite",
    icon: Megaphone,
    color: quantumColors.quantum.entangled,
    depth: 1,
    items: [
      {
        id: "campaigns",
        href: "/campaigns",
        label: "Campaigns",
        icon: Target,
        description: "Marketing campaigns",
        priority: 9,
        frequency: 80,
        keywords: ["campaigns", "marketing", "ads", "promotion"],
      },
      {
        id: "brand-atelier",
        href: "/brand-atelier",
        label: "Brand Atelier",
        icon: Palette,
        description: "Brand design suite",
        priority: 7,
        frequency: 45,
        keywords: ["brand", "design", "atelier", "creative", "branding"],
      },
      {
        id: "content",
        href: "/content",
        label: "Content Hub",
        icon: FileText,
        description: "Content management",
        priority: 8,
        frequency: 70,
        keywords: ["content", "hub", "articles", "blog", "copy"],
      },
    ],
  },
  {
    id: "analytics",
    label: "Analytics & Intelligence",
    icon: TrendingUp,
    color: quantumColors.quantum.coherent,
    depth: 1.5,
    items: [
      {
        id: "analytics",
        href: "/analytics",
        label: "Analytics",
        icon: BarChart3,
        description: "Performance insights",
        priority: 8,
        frequency: 75,
        keywords: ["analytics", "insights", "data", "metrics", "performance"],
      },
      {
        id: "reports",
        href: "/reports",
        label: "Reports",
        icon: FileText,
        description: "Custom reporting",
        priority: 7,
        frequency: 55,
        keywords: ["reports", "reporting", "custom", "data", "export"],
      },
      {
        id: "intelligence",
        href: "/intelligence",
        label: "Market Intelligence",
        icon: Lightbulb,
        description: "AI market analysis",
        priority: 6,
        frequency: 40,
        keywords: ["intelligence", "market", "analysis", "ai", "insights"],
        requiredMode: "expert",
      },
    ],
  },
  {
    id: "collaboration",
    label: "Team & Collaboration",
    icon: Users,
    color: quantumColors.quantum.tunneling,
    depth: 2,
    items: [
      {
        id: "team",
        href: "/team",
        label: "Team",
        icon: Users,
        description: "Team management",
        priority: 7,
        frequency: 60,
        keywords: ["team", "members", "users", "collaboration", "people"],
      },
      {
        id: "workspace",
        href: "/workspace",
        label: "Workspace",
        icon: Monitor,
        description: "Collaborative workspace",
        priority: 6,
        frequency: 35,
        keywords: ["workspace", "collaborate", "shared", "team", "work"],
      },
    ],
  },
  {
    id: "system",
    label: "System & Settings",
    icon: Settings,
    color: quantumColors.spatial.boundary,
    depth: 2.5,
    items: [
      {
        id: "settings",
        href: "/settings",
        label: "Settings",
        icon: Settings,
        description: "Platform configuration",
        priority: 6,
        frequency: 50,
        keywords: ["settings", "config", "preferences", "setup"],
      },
      {
        id: "admin",
        href: "/admin",
        label: "Admin Panel",
        icon: Shield,
        description: "System administration",
        priority: 4,
        frequency: 25,
        keywords: ["admin", "administration", "system", "manage"],
        requiredMode: "expert",
      },
    ],
  },
];

// === AI PREDICTION ENGINE ===

class NavigationAI {
  private usageHistory: Map<string, number> = new Map();
  private timeBasedPatterns: Map<number, string[]> = new Map(); // Hour -> frequently used items
  private contextPatterns: Map<string, string[]> = new Map(); // Current page -> likely next pages

  updateUsage(itemId: string) {
    const current = this.usageHistory.get(itemId) || 0;
    this.usageHistory.set(itemId, current + 1);

    // Update time-based patterns
    const hour = new Date().getHours();
    const hourlyItems = this.timeBasedPatterns.get(hour) || [];
    if (!hourlyItems.includes(itemId)) {
      hourlyItems.push(itemId);
      this.timeBasedPatterns.set(hour, hourlyItems);
    }
  }

  updateContextPattern(fromId: string, toId: string) {
    const patterns = this.contextPatterns.get(fromId) || [];
    if (!patterns.includes(toId)) {
      patterns.push(toId);
      this.contextPatterns.set(fromId, patterns);
    }
  }

  getPredictions(
    currentPath: string,
    mode: "wizard" | "expert",
    limit: number = 3,
  ): NavigationItem[] {
    const allItems = navigationGroups.flatMap((group) => group.items);
    const currentItem = allItems.find((item) => item.href === currentPath);
    const hour = new Date().getHours();

    // Calculate scores for each item
    const scores = new Map<string, number>();

    allItems.forEach((item) => {
      if (item.requiredMode && item.requiredMode !== mode) return;
      if (item.href === currentPath) return; // Don't suggest current page

      let score = 0;

      // Base priority score
      score += item.priority * 2;

      // Usage frequency score
      const usage = this.usageHistory.get(item.id) || 0;
      score += Math.min(usage * 0.5, 10); // Cap at 10

      // Time-based patterns
      const hourlyItems = this.timeBasedPatterns.get(hour) || [];
      if (hourlyItems.includes(item.id)) {
        score += 5;
      }

      // Context patterns
      if (currentItem) {
        const contextItems = this.contextPatterns.get(currentItem.id) || [];
        if (contextItems.includes(item.id)) {
          score += 8;
        }
      }

      // Mode bonus
      if (!item.requiredMode) score += 2; // Universal items get bonus
      if (item.requiredMode === mode) score += 4; // Mode-specific items get bigger bonus

      scores.set(item.id, score);
    });

    // Sort by score and return top predictions
    return Array.from(scores.entries())
      .sort(([, a], [, b]) => b - a)
      .slice(0, limit)
      .map(([id]) => allItems.find((item) => item.id === id)!)
      .filter(Boolean);
  }
}

// === VOICE COMMAND PROCESSOR ===

class NavigationVoiceProcessor {
  private allItems: NavigationItem[];

  constructor(items: NavigationItem[]) {
    this.allItems = items;
  }

  processCommand(transcript: string): NavigationItem | null {
    const normalized = transcript.toLowerCase().trim();

    // Direct matches
    for (const item of this.allItems) {
      // Check label match
      if (normalized.includes(item.label.toLowerCase())) {
        return item;
      }

      // Check keywords
      for (const keyword of item.keywords) {
        if (normalized.includes(keyword)) {
          return item;
        }
      }
    }

    // Fuzzy matching for common phrases
    if (
      normalized.includes("go to") ||
      normalized.includes("navigate to") ||
      normalized.includes("open")
    ) {
      const target = normalized.replace(/^(go to|navigate to|open)\s+/, "");
      return this.processCommand(target);
    }

    return null;
  }
}

// === MAIN COMPONENT ===

interface QuantumNavigationProps {
  className?: string;
}

export function QuantumNavigation({
  className: _className,
}: QuantumNavigationProps) {
  // Hooks
  const { mode, spatialPreferences, isTransitioning } = useMode();
  const _tokens = useAdaptiveTokens();
  const { suggestion: _aiSuggestion } = useAISuggestions();
  const {
    start: startVoice,
    stop: stopVoice,
    isActive: isVoiceActive,
  } = useVoiceControl();
  const pathname = usePathname();

  // State
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [predictions, setPredictions] = useState<NavigationItem[]>([]);
  const [hoveredItem, setHoveredItem] = useState<string | null>(null);
  const [groupStates, setGroupStates] = useState<Map<string, boolean>>(
    new Map(),
  );

  // Refs
  const aiEngineRef = useRef(new NavigationAI());
  const voiceProcessorRef = useRef(
    new NavigationVoiceProcessor(
      navigationGroups.flatMap((group) => group.items),
    ),
  );

  // Get filtered navigation groups based on mode
  const filteredGroups = useMemo(() => {
    return navigationGroups
      .map((group) => ({
        ...group,
        items: group.items.filter(
          (item) => !item.requiredMode || item.requiredMode === mode,
        ),
      }))
      .filter((group) => group.items.length > 0);
  }, [mode]);

  // Update predictions when path or mode changes
  useEffect(() => {
    const newPredictions = aiEngineRef.current.getPredictions(
      pathname,
      mode,
      mode === "wizard" ? 2 : 4,
    );
    setPredictions(newPredictions);
  }, [pathname, mode]);

  // Handle navigation item click
  const handleItemClick = useCallback((item: NavigationItem) => {
    aiEngineRef.current.updateUsage(item.id);
    setIsMobileOpen(false);
  }, []);

  // Handle voice command
  const _handleVoiceCommand = useCallback((transcript: string) => {
    const item = voiceProcessorRef.current.processCommand(transcript);
    if (item) {
      // Navigate to the item
      window.location.href = item.href;
    }
  }, []);

  // Toggle group collapse
  const toggleGroup = useCallback((groupId: string) => {
    setGroupStates((prev) => {
      const newStates = new Map(prev);
      newStates.set(groupId, !newStates.get(groupId));
      return newStates;
    });
  }, []);

  // Check if item is active
  const isItemActive = useCallback(
    (item: NavigationItem) => {
      return (
        pathname === item.href ||
        (item.href !== "/" && pathname.startsWith(item.href))
      );
    },
    [pathname],
  );

  // Don't show navigation on homepage
  if (pathname === "/") {
    return null;
  }

  // Compute dynamic styles based on mode and spatial preferences
  const navigationStyles = {
    container: {
      backdropFilter: spatialPreferences.holographicEnabled
        ? holographicEffects.blur.neural
        : holographicEffects.blur.light,
      background:
        mode === "wizard"
          ? "rgba(255, 255, 255, 0.95)"
          : "rgba(10, 10, 10, 0.95)",
      border:
        mode === "wizard"
          ? holographicEffects.borders.glass
          : holographicEffects.borders.neural,
      boxShadow: spatialPreferences.holographicEnabled
        ? holographicEffects.shadows.hologram
        : holographicEffects.shadows.depth,
    },
    item: (item: NavigationItem, isActive: boolean, isHovered: boolean) => ({
      background: isActive
        ? mode === "wizard"
          ? holographicEffects.glass.medium
          : holographicEffects.glass.neural
        : isHovered
          ? holographicEffects.glass.light
          : "transparent",
      border: isActive
        ? holographicEffects.borders.neural
        : isHovered
          ? holographicEffects.borders.quantum
          : "transparent",
      transform: `translateZ(${spatialPreferences.preferredDepth * (isHovered ? 8 : 0)}px) ${
        isHovered ? "translateY(-2px) scale(1.02)" : "translateY(0) scale(1)"
      }`,
      boxShadow:
        isActive || isHovered
          ? holographicEffects.shadows.neural
          : holographicEffects.shadows.depth,
      transition: `all ${neuralAnimations.duration.neural} ${neuralAnimations.easing.neural}`,
    }),
    group: (group: NavigationGroup) => ({
      transform: `perspective(1000px) rotateX(${group.depth * 2}deg) translateZ(${group.depth * 20}px)`,
      borderLeft: `2px solid ${group.color}`,
      filter: spatialPreferences.holographicEnabled
        ? "drop-shadow(0 0 10px rgba(0, 229, 255, 0.3))"
        : "none",
    }),
  };

  return (
    <>
      {/* Desktop Quantum Sidebar */}
      <aside
        className={`
          fixed top-0 left-0 h-full transition-all duration-500 z-40 hidden md:flex flex-col
          ${isCollapsed ? "w-20" : mode === "wizard" ? "w-80" : "w-72"}
          ${isTransitioning ? "animate-pulse" : ""}
        `}
        style={navigationStyles.container}
      >
        {/* Quantum Header */}
        <div className="flex items-center justify-between p-6 border-b border-opacity-30">
          <div
            className={`flex items-center space-x-3 ${isCollapsed ? "justify-center" : ""}`}
          >
            <div
              className="w-10 h-10 rounded-xl flex items-center justify-center relative overflow-hidden"
              style={{
                background: quantumColors.holographic.depth,
                boxShadow: holographicEffects.shadows.hologram,
              }}
            >
              <Crown className="w-6 h-6 text-white relative z-10" />
              {spatialPreferences.particleEffects && (
                <div className="absolute inset-0 bg-gradient-to-tr from-transparent to-white opacity-20 animate-pulse" />
              )}
            </div>
            {!isCollapsed && (
              <div>
                <h1
                  className="text-2xl font-bold"
                  style={{ color: quantumColors.neural.primary }}
                >
                  HODOS
                </h1>
                <p className="text-sm opacity-70">
                  {mode === "wizard" ? "Guided Experience" : "Expert Mode"}
                </p>
              </div>
            )}
          </div>

          {/* Mode indicator and collapse button */}
          <div className="flex items-center space-x-2">
            {!isCollapsed && (
              <div
                className="px-2 py-1 rounded-full text-xs font-medium"
                style={{
                  background:
                    mode === "wizard"
                      ? quantumColors.quantum.coherent
                      : quantumColors.quantum.superposition,
                  color: "white",
                }}
              >
                {mode === "wizard" ? "Wizard" : "Expert"}
              </div>
            )}
            <button
              onClick={() => setIsCollapsed(!isCollapsed)}
              className="p-2 rounded-lg transition-all duration-200 hover:scale-110"
              style={{
                background: holographicEffects.glass.light,
                border: holographicEffects.borders.glass,
              }}
            >
              <ChevronRight
                className={`w-4 h-4 transition-transform ${isCollapsed ? "" : "rotate-180"}`}
              />
            </button>
          </div>
        </div>

        {/* AI Predictions Section */}
        {!isCollapsed && predictions.length > 0 && (
          <div className="p-4 border-b border-opacity-30">
            <div className="flex items-center space-x-2 mb-3">
              <Brain
                className="w-4 h-4"
                style={{ color: quantumColors.neural.primary }}
              />
              <span className="text-sm font-medium opacity-80">
                AI Suggestions
              </span>
            </div>
            <div className="space-y-2">
              {predictions.slice(0, mode === "wizard" ? 2 : 3).map((item) => {
                const isActive = isItemActive(item);
                const isHovered = hoveredItem === item.id;

                return (
                  <Link
                    key={item.id}
                    href={item.href}
                    onClick={() => handleItemClick(item)}
                    onMouseEnter={() => setHoveredItem(item.id)}
                    onMouseLeave={() => setHoveredItem(null)}
                    className="flex items-center space-x-2 p-2 rounded-lg transition-all duration-200 relative overflow-hidden"
                    style={navigationStyles.item(item, isActive, isHovered)}
                  >
                    <item.icon
                      className="w-4 h-4 flex-shrink-0"
                      style={{ color: quantumColors.neural.synaptic }}
                    />
                    <span className="text-sm font-medium truncate">
                      {item.label}
                    </span>
                    <Sparkles className="w-3 h-3 opacity-60 ml-auto" />
                  </Link>
                );
              })}
            </div>
          </div>
        )}

        {/* Search Bar with Voice */}
        {!isCollapsed && (
          <div className="p-4 border-b border-opacity-30">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 opacity-60" />
              <input
                type="text"
                placeholder={
                  mode === "wizard"
                    ? "What are you looking for?"
                    : "Search... (⌘K)"
                }
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-12 py-3 rounded-xl border-0 transition-all duration-200"
                style={{
                  background: holographicEffects.glass.light,
                  border: holographicEffects.borders.glass,
                }}
              />
              <button
                onClick={() => (isVoiceActive ? stopVoice() : startVoice())}
                className={`absolute right-3 top-1/2 transform -translate-y-1/2 p-1 rounded-lg transition-all duration-200 ${
                  isVoiceActive ? "animate-pulse" : ""
                }`}
                style={{
                  background: isVoiceActive
                    ? quantumColors.quantum.superposition
                    : holographicEffects.glass.light,
                  color: isVoiceActive ? "white" : "inherit",
                }}
              >
                <Headphones className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Navigation Groups */}
        <nav className="flex-1 p-4 space-y-4 overflow-y-auto">
          {filteredGroups.map((group) => {
            const isGroupCollapsed = groupStates.get(group.id) ?? false;

            return (
              <div
                key={group.id}
                className="space-y-2"
                style={navigationStyles.group(group)}
              >
                {/* Group Header */}
                {!isCollapsed && (
                  <button
                    onClick={() => toggleGroup(group.id)}
                    className="flex items-center justify-between w-full p-2 rounded-lg transition-all duration-200 hover:scale-[1.02]"
                    style={{
                      background: holographicEffects.glass.light,
                      border: holographicEffects.borders.glass,
                    }}
                  >
                    <div className="flex items-center space-x-3">
                      <group.icon
                        className="w-5 h-5"
                        style={{ color: group.color }}
                      />
                      <span className="font-semibold text-sm">
                        {group.label}
                      </span>
                    </div>
                    <ChevronDown
                      className={`w-4 h-4 transition-transform ${isGroupCollapsed ? "-rotate-90" : ""}`}
                    />
                  </button>
                )}

                {/* Group Items */}
                <div
                  className={`space-y-1 ${isGroupCollapsed && !isCollapsed ? "hidden" : ""}`}
                >
                  {group.items.map((item) => {
                    const isActive = isItemActive(item);
                    const isHovered = hoveredItem === item.id;

                    return (
                      <Link
                        key={item.id}
                        href={item.href}
                        onClick={() => handleItemClick(item)}
                        onMouseEnter={() => setHoveredItem(item.id)}
                        onMouseLeave={() => setHoveredItem(null)}
                        className={`
                          flex items-center space-x-3 p-3 rounded-xl transition-all duration-300 relative overflow-hidden
                          ${isCollapsed ? "justify-center" : ""}
                        `}
                        style={navigationStyles.item(item, isActive, isHovered)}
                        title={isCollapsed ? item.label : undefined}
                      >
                        {/* Neural glow effect for active items */}
                        {isActive && spatialPreferences.holographicEnabled && (
                          <div
                            className="absolute inset-0 opacity-20 animate-pulse"
                            style={{ background: quantumColors.neural.primary }}
                          />
                        )}

                        <item.icon
                          className="w-5 h-5 flex-shrink-0 relative z-10"
                          style={{
                            color: isActive
                              ? quantumColors.neural.primary
                              : group.color,
                          }}
                        />

                        {!isCollapsed && (
                          <>
                            <div className="flex-1 relative z-10">
                              <div className="font-medium text-sm">
                                {item.label}
                              </div>
                              <div className="text-xs opacity-70">
                                {item.description}
                              </div>
                            </div>
                            {item.badge && (
                              <span
                                className="px-2 py-1 rounded-full text-xs font-medium relative z-10"
                                style={{
                                  background: isActive
                                    ? quantumColors.neural.background
                                    : holographicEffects.glass.light,
                                  color: isActive
                                    ? quantumColors.neural.primary
                                    : "inherit",
                                }}
                              >
                                {item.badge}
                              </span>
                            )}
                          </>
                        )}
                      </Link>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </nav>

        {/* Quantum User Profile */}
        <div className="p-4 border-t border-opacity-30">
          <div
            className={`flex items-center space-x-3 p-3 rounded-xl transition-all duration-200 hover:scale-[1.02] ${
              isCollapsed ? "justify-center" : ""
            }`}
            style={{
              background: holographicEffects.glass.light,
              border: holographicEffects.borders.glass,
            }}
          >
            <div
              className="w-10 h-10 rounded-full flex items-center justify-center text-white font-medium relative overflow-hidden"
              style={{
                background: quantumColors.holographic.depth,
                boxShadow: holographicEffects.shadows.neural,
              }}
            >
              U
              {spatialPreferences.particleEffects && (
                <div className="absolute inset-0 bg-gradient-to-tr from-transparent to-white opacity-10 animate-pulse" />
              )}
            </div>
            {!isCollapsed && (
              <div className="flex-1">
                <div className="font-medium text-sm">User Name</div>
                <div className="text-xs opacity-70">
                  {mode === "wizard" ? "Learning Mode" : "Expert Level"}
                </div>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Mobile Quantum Header */}
      <header className="md:hidden fixed top-0 left-0 right-0 z-50 transition-all duration-300">
        <div
          className="flex items-center justify-between p-4"
          style={navigationStyles.container}
        >
          <div className="flex items-center space-x-3">
            <button
              onClick={() => setIsMobileOpen(true)}
              className="p-2 rounded-lg transition-all duration-200 hover:scale-110"
              style={{
                background: holographicEffects.glass.light,
                border: holographicEffects.borders.glass,
              }}
            >
              <Menu className="w-6 h-6" />
            </button>
            <div className="flex items-center space-x-2">
              <div
                className="w-8 h-8 rounded-lg flex items-center justify-center"
                style={{
                  background: quantumColors.holographic.depth,
                  boxShadow: holographicEffects.shadows.hologram,
                }}
              >
                <Crown className="w-5 h-5 text-white" />
              </div>
              <h1
                className="text-lg font-bold"
                style={{ color: quantumColors.neural.primary }}
              >
                HODOS
              </h1>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            <button className="p-2 rounded-lg relative transition-all duration-200 hover:scale-110">
              <Bell className="w-5 h-5" />
              <span
                className="absolute -top-1 -right-1 w-4 h-4 text-white text-xs rounded-full flex items-center justify-center"
                style={{ background: quantumColors.quantum.superposition }}
              >
                3
              </span>
            </button>
            <div
              className="w-8 h-8 rounded-full flex items-center justify-center text-white font-medium text-sm"
              style={{
                background: quantumColors.holographic.depth,
                boxShadow: holographicEffects.shadows.neural,
              }}
            >
              U
            </div>
          </div>
        </div>
      </header>

      {/* Mobile Quantum Sidebar */}
      {isMobileOpen && (
        <div className="md:hidden fixed inset-0 z-50">
          <div
            className="absolute inset-0"
            onClick={() => setIsMobileOpen(false)}
            style={{
              background: "rgba(0, 0, 0, 0.5)",
              backdropFilter: holographicEffects.blur.heavy,
            }}
          />
          <aside
            className="absolute top-0 left-0 h-full w-80 shadow-xl overflow-y-auto"
            style={navigationStyles.container}
          >
            {/* Mobile content - similar structure to desktop but optimized for mobile */}
            <div className="p-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center"
                    style={{
                      background: quantumColors.holographic.depth,
                      boxShadow: holographicEffects.shadows.hologram,
                    }}
                  >
                    <Crown className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h1
                      className="text-xl font-bold"
                      style={{ color: quantumColors.neural.primary }}
                    >
                      HODOS
                    </h1>
                    <p className="text-sm opacity-70">
                      {mode === "wizard" ? "Guided Mode" : "Expert Mode"}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setIsMobileOpen(false)}
                  className="p-2 rounded-lg transition-all duration-200"
                  style={{
                    background: holographicEffects.glass.light,
                    border: holographicEffects.borders.glass,
                  }}
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Mobile navigation content */}
            <nav className="flex-1 p-4 space-y-3">
              {filteredGroups.map((group) => (
                <div key={group.id} className="space-y-2">
                  <div
                    className="flex items-center space-x-3 p-3 rounded-lg"
                    style={{
                      background: holographicEffects.glass.light,
                      borderLeft: `3px solid ${group.color}`,
                    }}
                  >
                    <group.icon
                      className="w-5 h-5"
                      style={{ color: group.color }}
                    />
                    <span className="font-semibold">{group.label}</span>
                  </div>

                  <div className="ml-4 space-y-1">
                    {group.items.map((item) => {
                      const isActive = isItemActive(item);

                      return (
                        <Link
                          key={item.id}
                          href={item.href}
                          onClick={() => handleItemClick(item)}
                          className="flex items-center space-x-3 p-3 rounded-lg transition-all duration-200"
                          style={navigationStyles.item(item, isActive, false)}
                        >
                          <item.icon
                            className="w-5 h-5 flex-shrink-0"
                            style={{ color: group.color }}
                          />
                          <div className="flex-1">
                            <div className="font-medium">{item.label}</div>
                            <div className="text-sm opacity-70">
                              {item.description}
                            </div>
                          </div>
                          {item.badge && (
                            <span
                              className="px-2 py-1 rounded-full text-xs font-medium"
                              style={{
                                background: holographicEffects.glass.medium,
                                color: group.color,
                              }}
                            >
                              {item.badge}
                            </span>
                          )}
                        </Link>
                      );
                    })}
                  </div>
                </div>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* Content Spacers */}
      <div
        className={`hidden md:block transition-all duration-500 ${
          isCollapsed ? "w-20" : mode === "wizard" ? "w-80" : "w-72"
        }`}
      />
      <div className="md:hidden h-16" />
    </>
  );
}
