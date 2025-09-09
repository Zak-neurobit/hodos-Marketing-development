"use client";

import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
} from "react";
import {
  UIMode,
  Theme,
  Density,
  MotionLevel,
  QuantumDesignToken,
  quantumConfig,
} from "@/lib/quantum-design-system";

interface QuantumModeContextType {
  // Current Settings
  mode: UIMode;
  theme: Theme;
  density: Density;
  motion: MotionLevel;

  // Feature Flags
  aiEnabled: boolean;
  voiceEnabled: boolean;
  gestureEnabled: boolean;
  spatialEnabled: boolean;

  // Mode Switching
  setMode: (mode: UIMode) => void;
  toggleMode: () => void;

  // Theme Controls
  setTheme: (theme: Theme) => void;
  setDensity: (density: Density) => void;
  setMotion: (motion: MotionLevel) => void;

  // Feature Controls
  toggleAI: () => void;
  toggleVoice: () => void;
  toggleGesture: () => void;
  toggleSpatial: () => void;

  // Presets
  applyPreset: (
    preset: "beginner" | "power-user" | "accessibility" | "cinematic",
  ) => void;

  // System
  config: QuantumDesignToken;
  isInitialized: boolean;
}

const QuantumModeContext = createContext<QuantumModeContextType | undefined>(
  undefined,
);

export function QuantumModeProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [config, setConfig] = useState<QuantumDesignToken>(quantumConfig);
  const [isInitialized, setIsInitialized] = useState(false);

  // Initialize from localStorage
  useEffect(() => {
    const stored = localStorage.getItem("quantum-config");
    if (stored) {
      try {
        const parsed = JSON.parse(stored);
        setConfig(parsed);
      } catch (e) {
        console.error("Failed to parse stored config:", e);
      }
    }
    setIsInitialized(true);
  }, []);

  const applyThemeVariables = useCallback(() => {
    const root = document.documentElement;

    // Apply motion preferences
    if (config.motion === "reduced" || config.motion === "none") {
      root.classList.add("reduce-motion");
    } else {
      root.classList.remove("reduce-motion");
    }

    // Apply density
    root.setAttribute("data-density", config.density);

    // Apply theme
    root.setAttribute("data-theme", config.theme);

    // Apply mode
    root.setAttribute("data-mode", config.mode);
  }, [config]);

  // Persist to localStorage
  useEffect(() => {
    if (isInitialized) {
      localStorage.setItem("quantum-config", JSON.stringify(config));

      // Apply CSS variables for current theme
      applyThemeVariables();
    }
  }, [config, isInitialized, applyThemeVariables]);

  const setMode = useCallback((mode: UIMode) => {
    setConfig((prev) => ({ ...prev, mode }));
  }, []);

  const toggleMode = useCallback(() => {
    setConfig((prev) => ({
      ...prev,
      mode:
        prev.mode === "wizard"
          ? "expert"
          : prev.mode === "expert"
            ? "hybrid"
            : prev.mode === "hybrid"
              ? "neural"
              : "wizard",
    }));
  }, []);

  const setTheme = useCallback((theme: Theme) => {
    setConfig((prev) => ({ ...prev, theme }));
  }, []);

  const setDensity = useCallback((density: Density) => {
    setConfig((prev) => ({ ...prev, density }));
  }, []);

  const setMotion = useCallback((motion: MotionLevel) => {
    setConfig((prev) => ({ ...prev, motion }));
  }, []);

  const toggleAI = useCallback(() => {
    setConfig((prev) => ({
      ...prev,
      intelligence: {
        ...prev.intelligence,
        aiSuggestions: !prev.intelligence.aiSuggestions,
        predictiveActions: !prev.intelligence.aiSuggestions,
      },
    }));
  }, []);

  const toggleVoice = useCallback(() => {
    setConfig((prev) => ({
      ...prev,
      interaction: {
        ...prev.interaction,
        voice: !prev.interaction.voice,
      },
    }));
  }, []);

  const toggleGesture = useCallback(() => {
    setConfig((prev) => ({
      ...prev,
      interaction: {
        ...prev.interaction,
        gesture: !prev.interaction.gesture,
      },
    }));
  }, []);

  const toggleSpatial = useCallback(() => {
    setConfig((prev) => ({
      ...prev,
      interaction: {
        ...prev.interaction,
        spatial: !prev.interaction.spatial,
      },
    }));
  }, []);

  const applyPreset = useCallback(
    (preset: "beginner" | "power-user" | "accessibility" | "cinematic") => {
      switch (preset) {
        case "beginner":
          setConfig({
            mode: "wizard",
            theme: "minimal",
            density: "comfortable",
            motion: "reduced",
            intelligence: {
              aiSuggestions: true,
              predictiveActions: true,
              neuralAdaptation: false,
              quantumComputing: false,
            },
            interaction: {
              voice: false,
              gesture: false,
              thought: false,
              spatial: false,
            },
          });
          break;

        case "power-user":
          setConfig({
            mode: "expert",
            theme: "quantum",
            density: "compact",
            motion: "full",
            intelligence: {
              aiSuggestions: true,
              predictiveActions: true,
              neuralAdaptation: true,
              quantumComputing: false,
            },
            interaction: {
              voice: true,
              gesture: true,
              thought: false,
              spatial: true,
            },
          });
          break;

        case "accessibility":
          setConfig({
            mode: "wizard",
            theme: "minimal",
            density: "spacious",
            motion: "none",
            intelligence: {
              aiSuggestions: true,
              predictiveActions: false,
              neuralAdaptation: false,
              quantumComputing: false,
            },
            interaction: {
              voice: true,
              gesture: false,
              thought: false,
              spatial: false,
            },
          });
          break;

        case "cinematic":
          setConfig({
            mode: "hybrid",
            theme: "holographic",
            density: "adaptive",
            motion: "cinematic",
            intelligence: {
              aiSuggestions: true,
              predictiveActions: true,
              neuralAdaptation: true,
              quantumComputing: false,
            },
            interaction: {
              voice: true,
              gesture: true,
              thought: false,
              spatial: true,
            },
          });
          break;
      }
    },
    [],
  );

  const value: QuantumModeContextType = {
    mode: config.mode,
    theme: config.theme,
    density: config.density,
    motion: config.motion,
    aiEnabled: config.intelligence.aiSuggestions,
    voiceEnabled: config.interaction.voice,
    gestureEnabled: config.interaction.gesture,
    spatialEnabled: config.interaction.spatial,
    setMode,
    toggleMode,
    setTheme,
    setDensity,
    setMotion,
    toggleAI,
    toggleVoice,
    toggleGesture,
    toggleSpatial,
    applyPreset,
    config,
    isInitialized,
  };

  return (
    <QuantumModeContext.Provider value={value}>
      {children}
    </QuantumModeContext.Provider>
  );
}

export function useQuantumMode() {
  const context = useContext(QuantumModeContext);
  if (!context) {
    throw new Error("useQuantumMode must be used within a QuantumModeProvider");
  }
  return context;
}
