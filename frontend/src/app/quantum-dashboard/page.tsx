"use client";

import React, { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useQuantumMode } from "@/contexts/QuantumModeContext";
import { QuantumNavigation } from "@/components/quantum/QuantumNavigation";
import {
  Brain,
  Sparkles,
  Zap,
  Activity,
  TrendingUp,
  BarChart3,
  Plus,
  RefreshCw,
  Mic,
  Eye,
  Layers,
  Info,
  AlertCircle,
  MoreHorizontal,
} from "lucide-react";
import dynamic from "next/dynamic";

// Lazy load heavy 3D components
const Quantum3DChart = dynamic(
  () => import("@/components/quantum/Quantum3DChart"),
  {
    ssr: false,
    loading: () => (
      <div className="h-full flex items-center justify-center">
        <Activity className="w-8 h-8 animate-pulse" />
      </div>
    ),
  },
);

interface Widget {
  id: string;
  type: "metric" | "chart" | "3d" | "ai" | "live";
  title: string;
  size: "small" | "medium" | "large" | "full";
  position: { x: number; y: number };
  data?: unknown;
  minimized?: boolean;
}

interface AISuggestion {
  id: string;
  type: "insight" | "action" | "warning";
  message: string;
  confidence: number;
  action?: () => void;
}

export default function QuantumDashboard() {
  const { mode, theme, aiEnabled, voiceEnabled } = useQuantumMode();
  const [widgets, setWidgets] = useState<Widget[]>([]);
  const [selectedTimeRange, setSelectedTimeRange] = useState("24h");
  const [aiSuggestions, setAiSuggestions] = useState<AISuggestion[]>([]);
  const [isListening, setIsListening] = useState(false);
  const [gestureMode] = useState(false);
  const [quantumView, setQuantumView] = useState<
    "normal" | "holographic" | "neural"
  >("normal");
  const dashboardRef = useRef<HTMLDivElement>(null);

  // Initialize default widgets based on mode
  useEffect(() => {
    const defaultWidgets: Widget[] =
      mode === "wizard"
        ? [
            {
              id: "revenue",
              type: "metric",
              title: "Revenue Flow",
              size: "medium",
              position: { x: 0, y: 0 },
            },
            {
              id: "users",
              type: "metric",
              title: "Active Users",
              size: "medium",
              position: { x: 1, y: 0 },
            },
            {
              id: "ai-insights",
              type: "ai",
              title: "AI Insights",
              size: "large",
              position: { x: 2, y: 0 },
            },
            {
              id: "performance",
              type: "chart",
              title: "Performance Metrics",
              size: "large",
              position: { x: 0, y: 1 },
            },
          ]
        : [
            {
              id: "revenue",
              type: "metric",
              title: "Revenue Flow",
              size: "small",
              position: { x: 0, y: 0 },
            },
            {
              id: "users",
              type: "metric",
              title: "Active Users",
              size: "small",
              position: { x: 1, y: 0 },
            },
            {
              id: "conversion",
              type: "metric",
              title: "Conversion Rate",
              size: "small",
              position: { x: 2, y: 0 },
            },
            {
              id: "traffic",
              type: "metric",
              title: "Traffic Sources",
              size: "small",
              position: { x: 3, y: 0 },
            },
            {
              id: "3d-analytics",
              type: "3d",
              title: "3D Analytics",
              size: "large",
              position: { x: 0, y: 1 },
            },
            {
              id: "ai-insights",
              type: "ai",
              title: "AI Command Center",
              size: "medium",
              position: { x: 2, y: 1 },
            },
            {
              id: "live-feed",
              type: "live",
              title: "Live Activity",
              size: "medium",
              position: { x: 0, y: 2 },
            },
            {
              id: "performance",
              type: "chart",
              title: "Performance Matrix",
              size: "large",
              position: { x: 2, y: 2 },
            },
          ];

    setWidgets(defaultWidgets);
  }, [mode]);

  // AI Suggestions Engine
  useEffect(() => {
    if (!aiEnabled) return;

    const generateSuggestions = () => {
      const suggestions: AISuggestion[] = [
        {
          id: "1",
          type: "insight",
          message:
            "Revenue increased 23% in the last 4 hours. Consider scaling campaigns.",
          confidence: 0.92,
          action: () => console.log("Scaling campaigns"),
        },
        {
          id: "2",
          type: "action",
          message:
            "Optimal time to launch email campaign detected. Click to prepare.",
          confidence: 0.87,
          action: () => console.log("Preparing campaign"),
        },
        {
          id: "3",
          type: "warning",
          message:
            "Unusual traffic pattern detected from organic search. Investigate?",
          confidence: 0.78,
          action: () => console.log("Investigating traffic"),
        },
      ];

      setAiSuggestions(suggestions);
    };

    generateSuggestions();
    const interval = setInterval(generateSuggestions, 30000); // Update every 30s

    return () => clearInterval(interval);
  }, [aiEnabled]);

  // Voice Commands
  useEffect(() => {
    if (!voiceEnabled || !isListening) return;

    // Voice command handling would go here
    console.log("Voice listening active");
  }, [voiceEnabled, isListening]);

  // Gesture Detection (Future feature)
  useEffect(() => {
    if (!gestureMode) return;

    // Gesture detection would integrate with camera API
    console.log("Gesture mode active");
  }, [gestureMode]);

  const MetricWidget = ({ widget }: { widget: Widget }) => {
    const [value, setValue] = useState(0);
    const targetValue = Math.floor(Math.random() * 10000);

    useEffect(() => {
      const timer = setTimeout(() => setValue(targetValue), 100);
      return () => clearTimeout(timer);
    }, [targetValue]);

    return (
      <motion.div
        layout
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        whileHover={{ scale: 1.02 }}
        className={`
          relative overflow-hidden rounded-2xl p-6
          bg-gradient-to-br from-slate-900/90 to-slate-800/90
          backdrop-blur-xl border border-slate-700/50
          ${theme === "holographic" ? "holographic-card" : ""}
        `}
      >
        {theme === "quantum" && (
          <div className="absolute inset-0 opacity-30">
            <div className="quantum-particles" />
          </div>
        )}

        <div className="relative z-10">
          <div className="flex items-start justify-between mb-4">
            <div className="p-2 rounded-lg bg-gradient-to-br from-violet-500/20 to-purple-500/20">
              <Activity className="w-5 h-5 text-violet-400" />
            </div>
            <button className="p-1 hover:bg-slate-700/50 rounded-lg transition-colors">
              <MoreHorizontal className="w-4 h-4 text-slate-400" />
            </button>
          </div>

          <h3 className="text-sm font-medium text-slate-400 mb-1">
            {widget.title}
          </h3>
          <div className="flex items-baseline gap-2">
            <motion.div
              animate={{ opacity: 1 }}
              transition={{ duration: 0.5 }}
              className="text-3xl font-bold text-white"
            >
              ${value.toLocaleString()}
            </motion.div>
            <div className="flex items-center gap-1 text-xs">
              <TrendingUp className="w-3 h-3 text-emerald-400" />
              <span className="text-emerald-400">+12.3%</span>
            </div>
          </div>

          {mode === "wizard" && aiEnabled && (
            <div className="mt-3 p-2 rounded-lg bg-violet-500/10 border border-violet-500/20">
              <div className="flex items-center gap-2">
                <Sparkles className="w-3 h-3 text-violet-400" />
                <span className="text-xs text-violet-300">
                  AI: Trending above forecast
                </span>
              </div>
            </div>
          )}
        </div>
      </motion.div>
    );
  };

  const AIInsightsWidget = ({ widget }: { widget: Widget }) => (
    <motion.div
      layout
      initial={{ scale: 0.9, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className="relative overflow-hidden rounded-2xl p-6 bg-gradient-to-br from-violet-900/20 to-purple-900/20 backdrop-blur-xl border border-violet-700/50"
    >
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-gradient-to-br from-violet-500 to-purple-500">
            <Brain className="w-6 h-6 text-white" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">{widget.title}</h3>
            <p className="text-xs text-slate-400">Powered by Quantum AI</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-2 py-1 rounded-full bg-emerald-500/20 text-emerald-400 text-xs">
            Live
          </span>
          <button className="p-1 hover:bg-slate-700/50 rounded-lg transition-colors">
            <RefreshCw className="w-4 h-4 text-slate-400" />
          </button>
        </div>
      </div>

      <div className="space-y-3">
        {aiSuggestions.map((suggestion) => (
          <motion.div
            key={suggestion.id}
            initial={{ x: -20, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            className={`
              p-3 rounded-lg border cursor-pointer transition-all
              ${suggestion.type === "insight" ? "bg-blue-500/10 border-blue-500/30 hover:border-blue-400" : ""}
              ${suggestion.type === "action" ? "bg-emerald-500/10 border-emerald-500/30 hover:border-emerald-400" : ""}
              ${suggestion.type === "warning" ? "bg-amber-500/10 border-amber-500/30 hover:border-amber-400" : ""}
            `}
            onClick={suggestion.action}
          >
            <div className="flex items-start gap-3">
              <div className="mt-0.5">
                {suggestion.type === "insight" && (
                  <Info className="w-4 h-4 text-blue-400" />
                )}
                {suggestion.type === "action" && (
                  <Zap className="w-4 h-4 text-emerald-400" />
                )}
                {suggestion.type === "warning" && (
                  <AlertCircle className="w-4 h-4 text-amber-400" />
                )}
              </div>
              <div className="flex-1">
                <p className="text-sm text-white">{suggestion.message}</p>
                <div className="flex items-center gap-2 mt-1">
                  <div className="flex-1 h-1 bg-slate-700 rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${suggestion.confidence * 100}%` }}
                      transition={{ duration: 1, delay: 0.5 }}
                      className="h-full bg-gradient-to-r from-violet-500 to-purple-500"
                    />
                  </div>
                  <span className="text-xs text-slate-400">
                    {Math.round(suggestion.confidence * 100)}% confidence
                  </span>
                </div>
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      {mode === "expert" && (
        <div className="mt-4 flex items-center gap-2">
          <button className="flex-1 px-3 py-2 bg-violet-500/20 hover:bg-violet-500/30 border border-violet-500/50 rounded-lg text-sm text-violet-300 transition-colors">
            View All Insights
          </button>
          <button className="px-3 py-2 bg-slate-700/50 hover:bg-slate-700 border border-slate-600/50 rounded-lg text-sm text-slate-300 transition-colors">
            Configure AI
          </button>
        </div>
      )}
    </motion.div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950">
      <QuantumNavigation />

      {/* Main Dashboard Area */}
      <div className="ml-20 lg:ml-72 p-6">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-3xl font-bold text-white mb-2">
                Quantum Dashboard
              </h1>
              <p className="text-slate-400">
                {mode === "wizard"
                  ? "Guided Analytics Mode"
                  : "Expert Command Center"}
              </p>
            </div>

            <div className="flex items-center gap-3">
              {/* Time Range Selector */}
              <div className="flex items-center bg-slate-800/50 backdrop-blur rounded-lg p-1">
                {["1h", "24h", "7d", "30d", "90d"].map((range) => (
                  <button
                    key={range}
                    onClick={() => setSelectedTimeRange(range)}
                    className={`
                      px-3 py-1.5 rounded-md text-xs font-medium transition-all
                      ${
                        selectedTimeRange === range
                          ? "bg-gradient-to-r from-violet-500 to-purple-500 text-white"
                          : "text-slate-400 hover:text-white"
                      }
                    `}
                  >
                    {range}
                  </button>
                ))}
              </div>

              {/* View Mode Selector */}
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setQuantumView("normal")}
                  className={`p-2 rounded-lg transition-colors ${
                    quantumView === "normal"
                      ? "bg-violet-500/20 text-violet-400"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  <Layers className="w-5 h-5" />
                </button>
                <button
                  onClick={() => setQuantumView("holographic")}
                  className={`p-2 rounded-lg transition-colors ${
                    quantumView === "holographic"
                      ? "bg-violet-500/20 text-violet-400"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  <Eye className="w-5 h-5" />
                </button>
                <button
                  onClick={() => setQuantumView("neural")}
                  className={`p-2 rounded-lg transition-colors ${
                    quantumView === "neural"
                      ? "bg-violet-500/20 text-violet-400"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  <Brain className="w-5 h-5" />
                </button>
              </div>

              {/* Action Buttons */}
              {voiceEnabled && (
                <button
                  onClick={() => setIsListening(!isListening)}
                  className={`p-2 rounded-lg transition-colors ${
                    isListening
                      ? "bg-red-500/20 text-red-400 animate-pulse"
                      : "bg-slate-800/50 text-slate-400 hover:text-white"
                  }`}
                >
                  <Mic className="w-5 h-5" />
                </button>
              )}

              <button className="p-2 bg-slate-800/50 text-slate-400 hover:text-white rounded-lg transition-colors">
                <RefreshCw className="w-5 h-5" />
              </button>

              <button className="px-4 py-2 bg-gradient-to-r from-violet-500 to-purple-500 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-violet-500/25 transition-all">
                <Plus className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* AI Status Bar */}
          {aiEnabled && (
            <motion.div
              initial={{ y: -20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              className="flex items-center gap-4 p-3 bg-gradient-to-r from-violet-900/20 to-purple-900/20 rounded-lg border border-violet-700/30"
            >
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
                <span className="text-xs text-slate-300">
                  AI Systems Online
                </span>
              </div>
              <div className="h-4 w-px bg-slate-700" />
              <div className="flex items-center gap-2">
                <Brain className="w-4 h-4 text-violet-400" />
                <span className="text-xs text-slate-300">65 Agents Active</span>
              </div>
              <div className="h-4 w-px bg-slate-700" />
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-cyan-400" />
                <span className="text-xs text-slate-300">
                  Processing 1.2M events/sec
                </span>
              </div>
            </motion.div>
          )}
        </div>

        {/* Dashboard Grid */}
        <div
          ref={dashboardRef}
          className="grid grid-cols-4 gap-6 auto-rows-[200px]"
        >
          <AnimatePresence mode="popLayout">
            {widgets.map((widget) => {
              const gridSpan =
                widget.size === "small"
                  ? "col-span-1"
                  : widget.size === "medium"
                    ? "col-span-2"
                    : widget.size === "large"
                      ? "col-span-2 row-span-2"
                      : "col-span-4 row-span-2";

              return (
                <motion.div
                  key={widget.id}
                  layout
                  className={gridSpan}
                  initial={{ scale: 0, opacity: 0 }}
                  animate={{ scale: 1, opacity: 1 }}
                  exit={{ scale: 0, opacity: 0 }}
                  transition={{ type: "spring", damping: 25, stiffness: 300 }}
                >
                  {widget.type === "metric" && <MetricWidget widget={widget} />}
                  {widget.type === "ai" && <AIInsightsWidget widget={widget} />}
                  {widget.type === "3d" && (
                    <div className="h-full rounded-2xl overflow-hidden border border-slate-700/50">
                      <Quantum3DChart />
                    </div>
                  )}
                  {widget.type === "chart" && (
                    <div className="h-full rounded-2xl bg-slate-900/50 backdrop-blur border border-slate-700/50 p-6">
                      <h3 className="text-white font-semibold mb-4">
                        {widget.title}
                      </h3>
                      <div className="h-full flex items-center justify-center text-slate-500">
                        <BarChart3 className="w-16 h-16 opacity-20" />
                      </div>
                    </div>
                  )}
                  {widget.type === "live" && (
                    <div className="h-full rounded-2xl bg-slate-900/50 backdrop-blur border border-slate-700/50 p-6">
                      <div className="flex items-center justify-between mb-4">
                        <h3 className="text-white font-semibold">
                          {widget.title}
                        </h3>
                        <span className="px-2 py-1 bg-red-500/20 text-red-400 text-xs rounded-full animate-pulse">
                          LIVE
                        </span>
                      </div>
                      <div className="space-y-2">
                        {[1, 2, 3].map((i) => (
                          <div
                            key={i}
                            className="flex items-center gap-2 text-sm text-slate-400"
                          >
                            <div className="w-2 h-2 bg-emerald-400 rounded-full" />
                            <span>User action logged {i * 3} seconds ago</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      </div>

      <style jsx global>{`
        .holographic-card {
          background-image: linear-gradient(
            135deg,
            rgba(139, 92, 246, 0.1) 0%,
            rgba(139, 92, 246, 0.05) 25%,
            transparent 50%,
            rgba(139, 92, 246, 0.05) 75%,
            rgba(139, 92, 246, 0.1) 100%
          );
        }

        .quantum-particles {
          background-image: radial-gradient(
            circle,
            rgba(139, 92, 246, 0.8) 1px,
            transparent 1px
          );
          background-size: 20px 20px;
          animation: float 20s linear infinite;
        }

        @keyframes float {
          0% {
            transform: translate(0, 0);
          }
          100% {
            transform: translate(-20px, -20px);
          }
        }
      `}</style>
    </div>
  );
}
