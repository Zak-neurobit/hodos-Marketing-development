"use client";

/**
 * HODOS Quantum Mode Context - Revolutionary Wizard/Expert Mode System
 *
 * Features:
 * - Seamless wizard ↔ expert mode switching
 * - AI-powered mode suggestions based on user behavior
 * - Automatic interface adaptation
 * - Neural learning patterns for optimal UX
 * - Spatial computing awareness
 * - Voice-controlled mode switching
 */

import React, {
  createContext,
  useContext,
  useCallback,
  useEffect,
  useState,
  useRef,
} from "react";
import { UserMode, designUtils } from "@/lib/design-tokens";

// === INTERFACES ===

interface UserBehaviorMetrics {
  clicksPerMinute: number;
  averageTaskTime: number;
  errorRate: number;
  featureUtilization: number;
  shortcutUsage: number;
  navigationPatterns: "linear" | "jumping" | "methodical";
  preferredComplexity: "simple" | "intermediate" | "advanced";
}

interface ModeTransition {
  from: UserMode;
  to: UserMode;
  reason: "user-request" | "ai-suggestion" | "auto-adapt" | "voice-command";
  timestamp: Date;
  confidence: number;
}

interface SpatialPreferences {
  preferredDepth: number;
  holographicEnabled: boolean;
  particleEffects: boolean;
  spatialAudio: boolean;
  gestureControls: boolean;
}

interface ModeContextValue {
  // Current state
  mode: UserMode;
  isTransitioning: boolean;
  transitionProgress: number;

  // User preferences
  autoModeEnabled: boolean;
  spatialPreferences: SpatialPreferences;

  // AI insights
  suggestedMode: UserMode | null;
  confidenceScore: number;
  behaviorMetrics: UserBehaviorMetrics;

  // Actions
  switchMode: (mode: UserMode, reason?: string) => Promise<void>;
  toggleMode: () => Promise<void>;
  enableAutoMode: (enabled: boolean) => void;
  acceptSuggestion: () => void;
  dismissSuggestion: () => void;
  updateSpatialPreferences: (preferences: Partial<SpatialPreferences>) => void;

  // Advanced features
  startVoiceMode: () => void;
  stopVoiceMode: () => void;
  isVoiceActive: boolean;

  // Analytics
  getUsageAnalytics: () => ModeTransition[];
  resetBehaviorMetrics: () => void;
}

// === CONTEXT CREATION ===

const ModeContext = createContext<ModeContextValue | null>(null);

// === CONSTANTS ===

const STORAGE_KEYS = {
  MODE: "hodos-quantum-mode",
  AUTO_MODE: "hodos-auto-mode",
  SPATIAL_PREFS: "hodos-spatial-preferences",
  BEHAVIOR_METRICS: "hodos-behavior-metrics",
  USAGE_HISTORY: "hodos-usage-history",
} as const;

const DEFAULT_SPATIAL_PREFERENCES: SpatialPreferences = {
  preferredDepth: 1.2,
  holographicEnabled: true,
  particleEffects: true,
  spatialAudio: false,
  gestureControls: false,
};

const DEFAULT_BEHAVIOR_METRICS: UserBehaviorMetrics = {
  clicksPerMinute: 0,
  averageTaskTime: 0,
  errorRate: 0,
  featureUtilization: 0,
  shortcutUsage: 0,
  navigationPatterns: "linear",
  preferredComplexity: "simple",
};

// === AI MODE ANALYZER ===

class NeuralModeAnalyzer {
  private metrics: UserBehaviorMetrics = DEFAULT_BEHAVIOR_METRICS;
  private history: ModeTransition[] = [];

  updateMetrics(newMetrics: Partial<UserBehaviorMetrics>) {
    this.metrics = { ...this.metrics, ...newMetrics };
  }

  analyzeSuggestedMode(currentMode: UserMode): {
    mode: UserMode;
    confidence: number;
  } {
    const {
      clicksPerMinute,
      averageTaskTime,
      errorRate,
      featureUtilization,
      shortcutUsage,
      navigationPatterns,
      preferredComplexity,
    } = this.metrics;

    let expertScore = 0;
    let wizardScore = 0;

    // High clicks per minute suggests expert comfort
    if (clicksPerMinute > 30) expertScore += 0.3;
    else wizardScore += 0.2;

    // Fast task completion suggests expertise
    if (averageTaskTime < 30) expertScore += 0.25;
    else wizardScore += 0.25;

    // Low error rate suggests expertise
    if (errorRate < 0.1) expertScore += 0.2;
    else wizardScore += 0.3;

    // High feature utilization suggests expert needs
    if (featureUtilization > 0.7) expertScore += 0.3;
    else wizardScore += 0.2;

    // Shortcut usage is expert behavior
    if (shortcutUsage > 0.5) expertScore += 0.4;
    else wizardScore += 0.1;

    // Navigation patterns analysis
    switch (navigationPatterns) {
      case "jumping":
        expertScore += 0.2;
        break;
      case "methodical":
        expertScore += 0.1;
        break;
      case "linear":
        wizardScore += 0.2;
        break;
    }

    // Complexity preference
    switch (preferredComplexity) {
      case "advanced":
        expertScore += 0.4;
        break;
      case "intermediate":
        expertScore += 0.1;
        wizardScore += 0.1;
        break;
      case "simple":
        wizardScore += 0.3;
        break;
    }

    const totalScore = expertScore + wizardScore;
    const expertConfidence = totalScore > 0 ? expertScore / totalScore : 0;
    const wizardConfidence = totalScore > 0 ? wizardScore / totalScore : 0;

    // Require high confidence for mode suggestions
    const threshold = 0.7;

    if (expertConfidence > threshold && currentMode === "wizard") {
      return { mode: "expert", confidence: expertConfidence };
    }

    if (wizardConfidence > threshold && currentMode === "expert") {
      return { mode: "wizard", confidence: wizardConfidence };
    }

    return {
      mode: currentMode,
      confidence: Math.max(expertConfidence, wizardConfidence),
    };
  }

  recordTransition(transition: ModeTransition) {
    this.history.push(transition);
    // Keep only last 100 transitions
    if (this.history.length > 100) {
      this.history = this.history.slice(-100);
    }
  }

  getHistory() {
    return [...this.history];
  }

  reset() {
    this.metrics = DEFAULT_BEHAVIOR_METRICS;
    this.history = [];
  }
}

// === VOICE RECOGNITION SYSTEM ===

class VoiceCommandProcessor {
  private recognition: SpeechRecognition | null = null;
  private isListening = false;
  private onCommand: ((command: string) => void) | null = null;

  constructor() {
    if (typeof window !== "undefined" && "webkitSpeechRecognition" in window) {
      const WindowWithSpeechRecognition = window as Window & {
        webkitSpeechRecognition: typeof SpeechRecognition;
      };
      this.recognition =
        new WindowWithSpeechRecognition.webkitSpeechRecognition();
      this.setupRecognition();
    } else if (typeof window !== "undefined" && "SpeechRecognition" in window) {
      this.recognition = new SpeechRecognition();
      this.setupRecognition();
    }
  }

  private setupRecognition() {
    if (!this.recognition) return;

    this.recognition.continuous = true;
    this.recognition.interimResults = false;
    this.recognition.lang = "en-US";

    this.recognition.onresult = (event) => {
      const transcript = event.results[event.results.length - 1][0].transcript
        .toLowerCase()
        .trim();
      this.processCommand(transcript);
    };

    this.recognition.onerror = (event) => {
      console.warn("Speech recognition error:", event.error);
    };
  }

  private processCommand(transcript: string) {
    const commands = {
      "switch to wizard mode": "wizard",
      "switch to expert mode": "expert",
      "toggle mode": "toggle",
      "wizard mode": "wizard",
      "expert mode": "expert",
      "beginner mode": "wizard",
      "advanced mode": "expert",
      "simple mode": "wizard",
    };

    const command = Object.keys(commands).find((cmd) =>
      transcript.includes(cmd),
    );
    if (command && this.onCommand) {
      this.onCommand(commands[command as keyof typeof commands]);
    }
  }

  start(onCommand: (command: string) => void) {
    if (!this.recognition) return false;

    this.onCommand = onCommand;
    this.recognition.start();
    this.isListening = true;
    return true;
  }

  stop() {
    if (!this.recognition) return;

    this.recognition.stop();
    this.isListening = false;
    this.onCommand = null;
  }

  get active() {
    return this.isListening;
  }
}

// === PROVIDER COMPONENT ===

export function ModeProvider({ children }: { children: React.ReactNode }) {
  // Core state
  const [mode, setMode] = useState<UserMode>("wizard");
  const [isTransitioning, setIsTransitioning] = useState(false);
  const [transitionProgress, setTransitionProgress] = useState(0);

  // Preferences
  const [autoModeEnabled, setAutoModeEnabled] = useState(true);
  const [spatialPreferences, setSpatialPreferences] =
    useState<SpatialPreferences>(DEFAULT_SPATIAL_PREFERENCES);

  // AI insights
  const [suggestedMode, setSuggestedMode] = useState<UserMode | null>(null);
  const [confidenceScore, setConfidenceScore] = useState(0);
  const [behaviorMetrics, setBehaviorMetrics] = useState<UserBehaviorMetrics>(
    DEFAULT_BEHAVIOR_METRICS,
  );

  // Voice control
  const [isVoiceActive, setIsVoiceActive] = useState(false);

  // References
  const analyzerRef = useRef(new NeuralModeAnalyzer());
  const voiceProcessorRef = useRef(new VoiceCommandProcessor());
  const metricsIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // === INITIALIZATION ===

  useEffect(() => {
    // Load saved preferences
    const savedMode = localStorage.getItem(
      STORAGE_KEYS.MODE,
    ) as UserMode | null;
    const savedAutoMode = localStorage.getItem(STORAGE_KEYS.AUTO_MODE);
    const savedSpatialPrefs = localStorage.getItem(STORAGE_KEYS.SPATIAL_PREFS);
    const savedMetrics = localStorage.getItem(STORAGE_KEYS.BEHAVIOR_METRICS);
    const savedHistory = localStorage.getItem(STORAGE_KEYS.USAGE_HISTORY);

    if (savedMode) setMode(savedMode);
    if (savedAutoMode) setAutoModeEnabled(JSON.parse(savedAutoMode));
    if (savedSpatialPrefs) setSpatialPreferences(JSON.parse(savedSpatialPrefs));
    if (savedMetrics) {
      const metrics = JSON.parse(savedMetrics);
      setBehaviorMetrics(metrics);
      analyzerRef.current.updateMetrics(metrics);
    }
    if (savedHistory) {
      const history: ModeTransition[] = JSON.parse(savedHistory);
      history.forEach((transition) =>
        analyzerRef.current.recordTransition(transition),
      );
    }

    // Start behavior monitoring
    const cleanup = startBehaviorMonitoring();
    const voiceProcessor = voiceProcessorRef.current;

    return () => {
      if (metricsIntervalRef.current) {
        clearInterval(metricsIntervalRef.current);
      }
      voiceProcessor.stop();
      if (cleanup) cleanup();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // === BEHAVIOR MONITORING ===

  const startBehaviorMonitoring = useCallback(() => {
    let clickCount = 0;
    const taskStartTime = Date.now();
    let errorCount = 0;
    let featureInteractions = 0;
    let shortcutCount = 0;

    // Track clicks
    const handleClick = () => {
      clickCount++;
      featureInteractions++;
    };

    // Track keyboard shortcuts
    const handleKeydown = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey) {
        shortcutCount++;
      }
    };

    // Track errors (could be expanded to track form validation errors, etc.)
    const handleError = () => {
      errorCount++;
    };

    document.addEventListener("click", handleClick);
    document.addEventListener("keydown", handleKeydown);
    window.addEventListener("error", handleError);

    // Update metrics every minute
    metricsIntervalRef.current = setInterval(() => {
      const currentTime = Date.now();
      const minutesElapsed = (currentTime - taskStartTime) / 60000;

      if (minutesElapsed > 0) {
        const newMetrics: Partial<UserBehaviorMetrics> = {
          clicksPerMinute: clickCount / minutesElapsed,
          averageTaskTime: minutesElapsed * 60, // in seconds
          errorRate: errorCount / Math.max(clickCount, 1),
          featureUtilization: Math.min(featureInteractions / 20, 1), // Normalize to 0-1
          shortcutUsage: shortcutCount / Math.max(clickCount, 1),
        };

        setBehaviorMetrics((prev) => ({ ...prev, ...newMetrics }));
        analyzerRef.current.updateMetrics(newMetrics);

        // Save to localStorage
        localStorage.setItem(
          STORAGE_KEYS.BEHAVIOR_METRICS,
          JSON.stringify({ ...behaviorMetrics, ...newMetrics }),
        );

        // Check for mode suggestions if auto mode is enabled
        if (autoModeEnabled) {
          const { mode: suggested, confidence } =
            analyzerRef.current.analyzeSuggestedMode(mode);
          if (suggested !== mode && confidence > 0.8) {
            setSuggestedMode(suggested);
            setConfidenceScore(confidence);
          }
        }
      }
    }, 60000); // Every minute

    return () => {
      document.removeEventListener("click", handleClick);
      document.removeEventListener("keydown", handleKeydown);
      window.removeEventListener("error", handleError);
    };
  }, [mode, autoModeEnabled, behaviorMetrics]);

  // === MODE SWITCHING FUNCTIONS ===

  const switchMode = useCallback(
    async (
      newMode: UserMode,
      reason: ModeTransition["reason"] = "user-request",
    ) => {
      if (newMode === mode || isTransitioning) return;

      setIsTransitioning(true);
      setTransitionProgress(0);

      // Animate transition progress
      const animateTransition = () => {
        return new Promise<void>((resolve) => {
          let progress = 0;
          const interval = setInterval(() => {
            progress += 5;
            setTransitionProgress(progress);

            if (progress >= 100) {
              clearInterval(interval);
              resolve();
            }
          }, 20); // 400ms total transition
        });
      };

      await animateTransition();

      // Record transition
      const transition: ModeTransition = {
        from: mode,
        to: newMode,
        reason,
        timestamp: new Date(),
        confidence: confidenceScore,
      };

      analyzerRef.current.recordTransition(transition);

      // Update mode
      setMode(newMode);
      localStorage.setItem(STORAGE_KEYS.MODE, newMode);

      // Save usage history
      const history = analyzerRef.current.getHistory();
      localStorage.setItem(STORAGE_KEYS.USAGE_HISTORY, JSON.stringify(history));

      // Clear suggestion if it was accepted
      if (suggestedMode === newMode) {
        setSuggestedMode(null);
        setConfidenceScore(0);
      }

      setIsTransitioning(false);
      setTransitionProgress(0);
    },
    [mode, isTransitioning, confidenceScore, suggestedMode],
  );

  const toggleMode = useCallback(async () => {
    const newMode = mode === "wizard" ? "expert" : "wizard";
    await switchMode(newMode, "user-request");
  }, [mode, switchMode]);

  // === SUGGESTION FUNCTIONS ===

  const acceptSuggestion = useCallback(() => {
    if (suggestedMode) {
      switchMode(suggestedMode, "ai-suggestion");
    }
  }, [suggestedMode, switchMode]);

  const dismissSuggestion = useCallback(() => {
    setSuggestedMode(null);
    setConfidenceScore(0);
  }, []);

  // === PREFERENCE FUNCTIONS ===

  const enableAutoMode = useCallback((enabled: boolean) => {
    setAutoModeEnabled(enabled);
    localStorage.setItem(STORAGE_KEYS.AUTO_MODE, JSON.stringify(enabled));

    if (!enabled) {
      setSuggestedMode(null);
      setConfidenceScore(0);
    }
  }, []);

  const updateSpatialPreferences = useCallback(
    (preferences: Partial<SpatialPreferences>) => {
      const newPrefs = { ...spatialPreferences, ...preferences };
      setSpatialPreferences(newPrefs);
      localStorage.setItem(
        STORAGE_KEYS.SPATIAL_PREFS,
        JSON.stringify(newPrefs),
      );
    },
    [spatialPreferences],
  );

  // === VOICE CONTROL FUNCTIONS ===

  const startVoiceMode = useCallback(() => {
    const success = voiceProcessorRef.current.start((command) => {
      switch (command) {
        case "wizard":
          switchMode("wizard", "voice-command");
          break;
        case "expert":
          switchMode("expert", "voice-command");
          break;
        case "toggle":
          toggleMode();
          break;
      }
    });

    setIsVoiceActive(success);
  }, [switchMode, toggleMode]);

  const stopVoiceMode = useCallback(() => {
    voiceProcessorRef.current.stop();
    setIsVoiceActive(false);
  }, []);

  // === ANALYTICS FUNCTIONS ===

  const getUsageAnalytics = useCallback(() => {
    return analyzerRef.current.getHistory();
  }, []);

  const resetBehaviorMetrics = useCallback(() => {
    setBehaviorMetrics(DEFAULT_BEHAVIOR_METRICS);
    analyzerRef.current.reset();
    localStorage.removeItem(STORAGE_KEYS.BEHAVIOR_METRICS);
    localStorage.removeItem(STORAGE_KEYS.USAGE_HISTORY);
  }, []);

  // === CONTEXT VALUE ===

  const contextValue: ModeContextValue = {
    // Current state
    mode,
    isTransitioning,
    transitionProgress,

    // User preferences
    autoModeEnabled,
    spatialPreferences,

    // AI insights
    suggestedMode,
    confidenceScore,
    behaviorMetrics,

    // Actions
    switchMode,
    toggleMode,
    enableAutoMode,
    acceptSuggestion,
    dismissSuggestion,
    updateSpatialPreferences,

    // Advanced features
    startVoiceMode,
    stopVoiceMode,
    isVoiceActive,

    // Analytics
    getUsageAnalytics,
    resetBehaviorMetrics,
  };

  return (
    <ModeContext.Provider value={contextValue}>{children}</ModeContext.Provider>
  );
}

// === HOOK ===

export function useMode() {
  const context = useContext(ModeContext);
  if (!context) {
    throw new Error("useMode must be used within a ModeProvider");
  }
  return context;
}

// === ADDITIONAL HOOKS FOR CONVENIENCE ===

export function useAdaptiveTokens() {
  const { mode } = useMode();
  return designUtils.getTokens(mode);
}

export function useModeTransition() {
  const { isTransitioning, transitionProgress } = useMode();
  return { isTransitioning, progress: transitionProgress };
}

export function useAISuggestions() {
  const {
    suggestedMode,
    confidenceScore,
    acceptSuggestion,
    dismissSuggestion,
  } = useMode();
  return {
    suggestion: suggestedMode,
    confidence: confidenceScore,
    accept: acceptSuggestion,
    dismiss: dismissSuggestion,
    hasSuggestion: suggestedMode !== null,
  };
}

export function useVoiceControl() {
  const { startVoiceMode, stopVoiceMode, isVoiceActive } = useMode();
  return {
    start: startVoiceMode,
    stop: stopVoiceMode,
    isActive: isVoiceActive,
  };
}
