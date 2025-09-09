// Quantum Design System - The Future of UI (2030 Edition)
// Revolutionary design tokens and system configuration

export type UIMode = "wizard" | "expert" | "hybrid" | "neural";
export type Theme = "quantum" | "holographic" | "spatial" | "minimal";
export type Density = "comfortable" | "compact" | "spacious" | "adaptive";
export type MotionLevel = "full" | "reduced" | "none" | "cinematic";

export interface QuantumDesignToken {
  mode: UIMode;
  theme: Theme;
  density: Density;
  motion: MotionLevel;
  intelligence: {
    aiSuggestions: boolean;
    predictiveActions: boolean;
    neuralAdaptation: boolean;
    quantumComputing: boolean;
  };
  interaction: {
    voice: boolean;
    gesture: boolean;
    thought: boolean; // Future neural interface
    spatial: boolean; // AR/VR
  };
}

export const quantumColors = {
  // Quantum Spectrum
  quantum: {
    primary: "hsl(250, 100%, 60%)", // Electric Violet
    secondary: "hsl(180, 100%, 50%)", // Quantum Cyan
    tertiary: "hsl(330, 100%, 60%)", // Neural Pink
    quaternary: "hsl(120, 100%, 50%)", // Matrix Green
  },

  // Holographic Palette
  holographic: {
    base: "linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #ffa0ae 75%, #ffd700 100%)",
    shimmer:
      "linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent)",
    glow: "radial-gradient(circle, rgba(102,126,234,0.5) 0%, transparent 70%)",
  },

  // Semantic Quantum States
  states: {
    superposition: "hsl(270, 100%, 65%)",
    entangled: "hsl(190, 100%, 55%)",
    collapsed: "hsl(0, 100%, 60%)",
    coherent: "hsl(150, 100%, 50%)",
  },

  // Neural Network Colors
  neural: {
    synapse: "#00ffff",
    neuron: "#ff00ff",
    dendrite: "#ffff00",
    axon: "#00ff00",
  },
};

export const quantumSpacing = {
  quantum: 0.25, // rem
  nano: 0.5,
  micro: 1,
  small: 1.5,
  medium: 2,
  large: 3,
  macro: 4,
  cosmic: 6,
};

export const quantumMotion = {
  // Transition Durations
  instant: "0ms",
  quick: "100ms",
  normal: "250ms",
  smooth: "400ms",
  cinematic: "600ms",

  // Easing Functions
  easing: {
    quantum: "cubic-bezier(0.25, 0.46, 0.45, 0.94)",
    bounce: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
    smooth: "cubic-bezier(0.4, 0, 0.2, 1)",
    sharp: "cubic-bezier(0.4, 0, 0.6, 1)",
  },

  // Spring Animations
  spring: {
    bouncy: { stiffness: 300, damping: 10 },
    smooth: { stiffness: 100, damping: 20 },
    slow: { stiffness: 50, damping: 30 },
  },
};

export const quantumTypography = {
  fonts: {
    display: "'Futura', 'Avenir Next', system-ui",
    heading: "'Inter', 'SF Pro Display', -apple-system",
    body: "'Inter', 'SF Pro Text', system-ui",
    mono: "'JetBrains Mono', 'SF Mono', monospace",
    neural: "'Orbitron', 'Exo 2', sans-serif", // Futuristic fonts
  },

  sizes: {
    quantum: "0.625rem", // 10px
    nano: "0.75rem", // 12px
    micro: "0.875rem", // 14px
    small: "1rem", // 16px
    medium: "1.125rem", // 18px
    large: "1.5rem", // 24px
    huge: "2rem", // 32px
    massive: "3rem", // 48px
    cosmic: "4rem", // 64px
  },

  weights: {
    light: 300,
    regular: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    black: 900,
  },
};

export const quantumShadows = {
  // Holographic Shadows
  holographic: {
    small:
      "0 2px 8px rgba(102, 126, 234, 0.15), 0 1px 2px rgba(244, 147, 251, 0.1)",
    medium:
      "0 4px 16px rgba(102, 126, 234, 0.2), 0 2px 4px rgba(244, 147, 251, 0.15)",
    large:
      "0 8px 32px rgba(102, 126, 234, 0.25), 0 4px 8px rgba(244, 147, 251, 0.2)",
    massive:
      "0 16px 64px rgba(102, 126, 234, 0.3), 0 8px 16px rgba(244, 147, 251, 0.25)",
  },

  // Neural Glow
  glow: {
    small: "0 0 10px rgba(0, 255, 255, 0.5)",
    medium: "0 0 20px rgba(0, 255, 255, 0.5), 0 0 40px rgba(0, 255, 255, 0.25)",
    large:
      "0 0 30px rgba(0, 255, 255, 0.5), 0 0 60px rgba(0, 255, 255, 0.25), 0 0 90px rgba(0, 255, 255, 0.1)",
  },

  // Quantum Field
  quantum: {
    field:
      "inset 0 0 50px rgba(102, 126, 234, 0.1), 0 0 100px rgba(102, 126, 234, 0.05)",
  },
};

export const quantumBreakpoints = {
  mobile: "640px",
  tablet: "768px",
  laptop: "1024px",
  desktop: "1280px",
  wide: "1536px",
  ultrawide: "1920px",
  quantum: "2560px", // Future displays
};

// Quantum Component Configurations
export interface ComponentModeConfig {
  enabled: boolean;
  features?: string[];
  shortcuts?: string[];
  aiAssisted?: boolean;
}

export interface ComponentAnimation {
  duration?: string;
  easing?: string;
  delay?: string;
  keyframes?: Record<string, unknown>;
}

export interface QuantumComponent {
  ai: {
    suggestions: boolean;
    predictive: boolean;
    learning: boolean;
  };
  modes: {
    wizard: ComponentModeConfig;
    expert: ComponentModeConfig;
    neural?: ComponentModeConfig;
  };
  interactions: {
    voice?: string[];
    gestures?: string[];
    thoughts?: string[]; // Future
  };
  animations: {
    enter?: ComponentAnimation;
    exit?: ComponentAnimation;
    hover?: ComponentAnimation;
    active?: ComponentAnimation;
  };
}

// Functional Groupings
export const functionalGroups = {
  marketing: {
    id: "marketing-hub",
    label: "Marketing Hub",
    icon: "rocket",
    color: quantumColors.quantum.primary,
    modules: [
      {
        id: "campaign-studio",
        label: "Campaign Studio",
        wizard: true,
        expert: true,
      },
      {
        id: "audience-intel",
        label: "Audience Intelligence",
        wizard: true,
        expert: true,
      },
      {
        id: "content-factory",
        label: "Content Factory",
        wizard: true,
        expert: true,
      },
      {
        id: "performance-command",
        label: "Performance Command",
        wizard: false,
        expert: true,
      },
    ],
  },

  operations: {
    id: "operations-center",
    label: "Operations Center",
    icon: "cpu",
    color: quantumColors.quantum.secondary,
    modules: [
      {
        id: "automation-engine",
        label: "Automation Engine",
        wizard: true,
        expert: true,
      },
      {
        id: "integration-center",
        label: "Integration Center",
        wizard: false,
        expert: true,
      },
      {
        id: "data-pipeline",
        label: "Data Pipeline",
        wizard: false,
        expert: true,
      },
      {
        id: "security-vault",
        label: "Security Vault",
        wizard: false,
        expert: true,
      },
    ],
  },

  intelligence: {
    id: "intelligence-suite",
    label: "Intelligence Suite",
    icon: "brain",
    color: quantumColors.quantum.tertiary,
    modules: [
      { id: "ai-fleet", label: "AI Agent Fleet", wizard: true, expert: true },
      {
        id: "predictive-analytics",
        label: "Predictive Analytics",
        wizard: true,
        expert: true,
      },
      {
        id: "market-research",
        label: "Market Research",
        wizard: true,
        expert: true,
      },
      {
        id: "competitive-intel",
        label: "Competitive Intel",
        wizard: false,
        expert: true,
      },
    ],
  },

  quantum: {
    id: "quantum-lab",
    label: "Quantum Lab",
    icon: "atom",
    color: quantumColors.quantum.quaternary,
    modules: [
      {
        id: "neural-interface",
        label: "Neural Interface",
        wizard: false,
        expert: true,
      },
      {
        id: "spatial-computing",
        label: "Spatial Computing",
        wizard: false,
        expert: true,
      },
      {
        id: "holographic-display",
        label: "Holographic Display",
        wizard: false,
        expert: true,
      },
      {
        id: "quantum-processor",
        label: "Quantum Processor",
        wizard: false,
        expert: true,
      },
    ],
  },
};

// Accessibility Features
export const quantumAccessibility = {
  focusRing: "0 0 0 3px rgba(102, 126, 234, 0.5)",
  highContrast: {
    foreground: "#000000",
    background: "#FFFFFF",
  },
  reducedMotion: {
    duration: "0ms",
    easing: "linear",
  },
};

// Export main configuration
export const quantumConfig: QuantumDesignToken = {
  mode: "hybrid",
  theme: "quantum",
  density: "adaptive",
  motion: "cinematic",
  intelligence: {
    aiSuggestions: true,
    predictiveActions: true,
    neuralAdaptation: true,
    quantumComputing: false, // Coming soon
  },
  interaction: {
    voice: true,
    gesture: true,
    thought: false, // Coming in 2030
    spatial: true,
  },
};
