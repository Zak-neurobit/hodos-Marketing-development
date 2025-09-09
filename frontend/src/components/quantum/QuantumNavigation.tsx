"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { useQuantumMode } from "@/contexts/QuantumModeContext";
import {
  functionalGroups,
  quantumColors,
  quantumMotion,
} from "@/lib/quantum-design-system";
import {
  Rocket,
  Cpu,
  Brain,
  Atom, // Group icons
  ChevronRight,
  ChevronDown,
  X,
  Wand2,
  Zap,
  Settings,
  HelpCircle,
  Mic,
  Command,
  Search,
  Bell,
  User,
  BarChart3,
  Users,
  Sparkles,
  Grid,
} from "lucide-react";

const iconMap: Record<string, React.ReactNode> = {
  rocket: <Rocket className="w-5 h-5" />,
  cpu: <Cpu className="w-5 h-5" />,
  brain: <Brain className="w-5 h-5" />,
  atom: <Atom className="w-5 h-5" />,
};

export function QuantumNavigation() {
  const pathname = usePathname();
  const { mode, theme, aiEnabled, voiceEnabled, toggleMode, setMode } =
    useQuantumMode();
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [activeGroup, setActiveGroup] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [showCommandPalette, setShowCommandPalette] = useState(false);
  const [voiceListening, setVoiceListening] = useState(false);
  const searchRef = useRef<HTMLInputElement>(null);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Command palette
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setShowCommandPalette(true);
      }

      // Quick mode switch
      if ((e.metaKey || e.ctrlKey) && e.key === "m") {
        e.preventDefault();
        toggleMode();
      }

      // Focus search
      if ((e.metaKey || e.ctrlKey) && e.key === "/") {
        e.preventDefault();
        searchRef.current?.focus();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [toggleMode]);

  // Voice command setup
  useEffect(() => {
    if (!voiceEnabled || !voiceListening) return;

    const handleVoiceCommand = (command: string) => {
      // Process voice commands
      if (command.includes("wizard mode")) setMode("wizard");
      if (command.includes("expert mode")) setMode("expert");
      if (command.includes("search")) searchRef.current?.focus();
      if (command.includes("collapse")) setIsCollapsed(!isCollapsed);

      setVoiceListening(false);
    };

    // This would integrate with Web Speech API
    // For now, it's a placeholder for voice functionality
    interface SpeechRecognitionEvent {
      results: {
        [index: number]: {
          [index: number]: {
            transcript: string;
          };
        };
      };
    }

    const recognition =
      typeof window !== "undefined" && "webkitSpeechRecognition" in window
        ? new (
            window as { webkitSpeechRecognition: new () => SpeechRecognition }
          ).webkitSpeechRecognition()
        : null;

    if (recognition) {
      recognition.continuous = false;
      recognition.interimResults = false;

      recognition.onresult = (event: SpeechRecognitionEvent) => {
        const command = event.results[0][0].transcript.toLowerCase();
        handleVoiceCommand(command);
      };

      recognition.start();

      return () => {
        recognition.stop();
      };
    }
  }, [voiceListening, voiceEnabled, setMode, isCollapsed]);

  const getVisibleModules = (
    group: (typeof functionalGroups)[keyof typeof functionalGroups],
  ) => {
    return group.modules.filter((module) => {
      if (mode === "wizard") return module.wizard;
      if (mode === "expert") return module.expert;
      return true; // hybrid/neural shows all
    });
  };

  const navVariants = {
    expanded: { width: 280, transition: quantumMotion.spring.smooth },
    collapsed: { width: 80, transition: quantumMotion.spring.smooth },
  };

  const itemVariants = {
    hidden: { opacity: 0, x: -20 },
    visible: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: -20 },
  };

  return (
    <>
      <motion.nav
        initial="expanded"
        animate={isCollapsed ? "collapsed" : "expanded"}
        variants={navVariants}
        className={`
          fixed left-0 top-0 h-screen z-50
          bg-gradient-to-b from-slate-900/95 to-slate-950/95
          backdrop-blur-2xl border-r border-slate-800/50
          flex flex-col overflow-hidden
          ${theme === "holographic" ? "holographic-shimmer" : ""}
          ${theme === "quantum" ? "quantum-glow" : ""}
        `}
        style={{
          boxShadow:
            theme === "quantum" ? quantumColors.quantum.field : undefined,
        }}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-800/50">
          <AnimatePresence>
            {!isCollapsed && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex items-center gap-3"
              >
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center">
                  <Grid className="w-6 h-6 text-white" />
                </div>
                <div>
                  <h1 className="text-white font-bold">HODOS</h1>
                  <p className="text-xs text-slate-400">Quantum Platform</p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="p-2 hover:bg-slate-800/50 rounded-lg transition-colors"
          >
            {isCollapsed ? (
              <ChevronRight className="w-5 h-5 text-slate-400" />
            ) : (
              <ChevronDown className="w-5 h-5 text-slate-400" />
            )}
          </button>
        </div>

        {/* Mode Switcher */}
        <div className="p-4 border-b border-slate-800/50">
          <AnimatePresence>
            {!isCollapsed ? (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="space-y-3"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Interface Mode
                  </span>
                  {aiEnabled && (
                    <Sparkles className="w-4 h-4 text-violet-400 animate-pulse" />
                  )}
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <button
                    onClick={() => setMode("wizard")}
                    className={`
                      px-3 py-2 rounded-lg text-xs font-medium transition-all
                      ${
                        mode === "wizard"
                          ? "bg-gradient-to-r from-violet-500 to-purple-500 text-white shadow-lg"
                          : "bg-slate-800/50 text-slate-400 hover:bg-slate-800"
                      }
                    `}
                  >
                    <Wand2 className="w-4 h-4 mx-auto mb-1" />
                    Wizard
                  </button>

                  <button
                    onClick={() => setMode("expert")}
                    className={`
                      px-3 py-2 rounded-lg text-xs font-medium transition-all
                      ${
                        mode === "expert"
                          ? "bg-gradient-to-r from-cyan-500 to-blue-500 text-white shadow-lg"
                          : "bg-slate-800/50 text-slate-400 hover:bg-slate-800"
                      }
                    `}
                  >
                    <Zap className="w-4 h-4 mx-auto mb-1" />
                    Expert
                  </button>
                </div>

                {/* Quick Actions */}
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setVoiceListening(!voiceListening)}
                    className={`
                      p-2 rounded-lg transition-all
                      ${
                        voiceListening
                          ? "bg-red-500/20 text-red-400"
                          : "bg-slate-800/50 text-slate-400 hover:bg-slate-800"
                      }
                    `}
                    disabled={!voiceEnabled}
                  >
                    <Mic className="w-4 h-4" />
                  </button>

                  <button
                    onClick={() => setShowCommandPalette(true)}
                    className="flex-1 px-3 py-2 bg-slate-800/50 text-slate-400 rounded-lg text-xs text-left hover:bg-slate-800 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <span>Quick Actions...</span>
                      <kbd className="px-1.5 py-0.5 bg-slate-900 rounded text-[10px]">
                        ⌘K
                      </kbd>
                    </div>
                  </button>
                </div>
              </motion.div>
            ) : (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex flex-col items-center gap-2"
              >
                <button
                  onClick={toggleMode}
                  className="p-2 bg-gradient-to-r from-violet-500 to-purple-500 rounded-lg"
                >
                  {mode === "wizard" ? (
                    <Wand2 className="w-5 h-5 text-white" />
                  ) : (
                    <Zap className="w-5 h-5 text-white" />
                  )}
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Search */}
        {!isCollapsed && (
          <div className="p-4 border-b border-slate-800/50">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
              <input
                ref={searchRef}
                type="text"
                placeholder="Search modules..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-slate-800/50 border border-slate-700/50 rounded-lg text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-violet-500/50"
              />
            </div>
          </div>
        )}

        {/* Navigation Groups */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {Object.entries(functionalGroups).map(([_key, group]) => {
            const visibleModules = getVisibleModules(group);
            if (visibleModules.length === 0) return null;

            const isActive = activeGroup === group.id;
            const Icon = iconMap[group.icon];

            return (
              <div key={group.id} className="space-y-2">
                <button
                  onClick={() => setActiveGroup(isActive ? null : group.id)}
                  className={`
                    w-full flex items-center gap-3 px-3 py-2 rounded-lg transition-all
                    ${
                      isActive
                        ? "bg-gradient-to-r from-slate-800 to-slate-700/50 text-white"
                        : "text-slate-400 hover:bg-slate-800/50 hover:text-white"
                    }
                  `}
                >
                  <div
                    className="p-2 rounded-lg"
                    style={{
                      background: `linear-gradient(135deg, ${group.color}33, ${group.color}11)`,
                      color: group.color,
                    }}
                  >
                    {Icon}
                  </div>

                  {!isCollapsed && (
                    <>
                      <span className="flex-1 text-left font-medium text-sm">
                        {group.label}
                      </span>
                      <ChevronRight
                        className={`w-4 h-4 transition-transform ${isActive ? "rotate-90" : ""}`}
                      />
                    </>
                  )}
                </button>

                {/* Modules */}
                <AnimatePresence>
                  {isActive && !isCollapsed && (
                    <motion.div
                      initial="hidden"
                      animate="visible"
                      exit="exit"
                      variants={{
                        visible: { transition: { staggerChildren: 0.05 } },
                      }}
                      className="ml-4 space-y-1"
                    >
                      {visibleModules.map((module) => (
                        <motion.div key={module.id} variants={itemVariants}>
                          <Link
                            href={`/${module.id}`}
                            className={`
                              flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-all
                              ${
                                pathname === `/${module.id}`
                                  ? "bg-violet-500/20 text-violet-400 border-l-2 border-violet-400"
                                  : "text-slate-500 hover:bg-slate-800/50 hover:text-slate-300"
                              }
                            `}
                          >
                            <div className="w-1.5 h-1.5 rounded-full bg-current" />
                            <span>{module.label}</span>
                            {mode === "wizard" && aiEnabled && (
                              <Sparkles className="w-3 h-3 ml-auto text-violet-400" />
                            )}
                          </Link>
                        </motion.div>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-800/50">
          {!isCollapsed ? (
            <div className="flex items-center gap-2">
              <button className="p-2 text-slate-400 hover:bg-slate-800/50 rounded-lg transition-colors">
                <Settings className="w-5 h-5" />
              </button>
              <button className="p-2 text-slate-400 hover:bg-slate-800/50 rounded-lg transition-colors">
                <HelpCircle className="w-5 h-5" />
              </button>
              <button className="p-2 text-slate-400 hover:bg-slate-800/50 rounded-lg transition-colors relative">
                <Bell className="w-5 h-5" />
                <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full" />
              </button>
              <div className="flex-1" />
              <button className="p-2 text-slate-400 hover:bg-slate-800/50 rounded-lg transition-colors">
                <User className="w-5 h-5" />
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2">
              <button className="p-2 text-slate-400 hover:bg-slate-800/50 rounded-lg transition-colors">
                <Settings className="w-5 h-5" />
              </button>
            </div>
          )}
        </div>
      </motion.nav>

      {/* Command Palette */}
      <AnimatePresence>
        {showCommandPalette && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 backdrop-blur-sm"
            onClick={() => setShowCommandPalette(false)}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-2xl bg-slate-900 rounded-2xl shadow-2xl border border-slate-800 overflow-hidden"
            >
              <div className="p-6">
                <div className="flex items-center gap-3 mb-4">
                  <Command className="w-6 h-6 text-violet-400" />
                  <h2 className="text-xl font-bold text-white">
                    Command Palette
                  </h2>
                  <div className="flex-1" />
                  <button
                    onClick={() => setShowCommandPalette(false)}
                    className="p-2 hover:bg-slate-800 rounded-lg transition-colors"
                  >
                    <X className="w-5 h-5 text-slate-400" />
                  </button>
                </div>

                <input
                  type="text"
                  placeholder="Type a command or search..."
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-violet-500"
                  autoFocus
                />

                <div className="mt-4 space-y-2">
                  <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                    Quick Actions
                  </div>
                  {[
                    {
                      icon: <Rocket className="w-4 h-4" />,
                      label: "Create Campaign",
                      shortcut: "⌘N",
                    },
                    {
                      icon: <Users className="w-4 h-4" />,
                      label: "View Audience",
                      shortcut: "⌘A",
                    },
                    {
                      icon: <BarChart3 className="w-4 h-4" />,
                      label: "Analytics",
                      shortcut: "⌘D",
                    },
                    {
                      icon: <Settings className="w-4 h-4" />,
                      label: "Settings",
                      shortcut: "⌘,",
                    },
                  ].map((action) => (
                    <button
                      key={action.label}
                      className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-800 rounded-lg transition-colors text-left"
                    >
                      <div className="text-slate-400">{action.icon}</div>
                      <span className="flex-1 text-white">{action.label}</span>
                      <kbd className="px-2 py-1 bg-slate-950 rounded text-xs text-slate-400">
                        {action.shortcut}
                      </kbd>
                    </button>
                  ))}
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <style jsx global>{`
        .holographic-shimmer {
          background-image: linear-gradient(
            45deg,
            transparent 30%,
            rgba(255, 255, 255, 0.1) 50%,
            transparent 70%
          );
          background-size: 200% 200%;
          animation: shimmer 3s infinite;
        }

        .quantum-glow {
          box-shadow:
            inset 0 0 50px rgba(102, 126, 234, 0.1),
            0 0 100px rgba(102, 126, 234, 0.05);
        }

        @keyframes shimmer {
          0% {
            background-position: 200% 200%;
          }
          100% {
            background-position: -200% -200%;
          }
        }

        .reduce-motion * {
          animation-duration: 0ms !important;
          transition-duration: 0ms !important;
        }
      `}</style>
    </>
  );
}
