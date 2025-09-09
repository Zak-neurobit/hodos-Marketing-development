/**
 * HODOS AI Marketing Platform Design System - Quantum Evolution
 * Revolutionary design system with neural interfaces, spatial computing, and holographic displays
 * Supporting wizard/expert modes with adaptive UI patterns for the 2030+ experience
 */

// === EXISTING HODOS COLORS (Preserved for backward compatibility) ===
export const colors = {
  lapis: {
    50: "#e6f0ff",
    100: "#cce1ff",
    200: "#99c3ff",
    300: "#66a5ff",
    400: "#3387ff",
    500: "#003f88", // Primary Lapis Lazuli
    600: "#002d63",
    700: "#001f44",
    800: "#001325",
    900: "#000a13",
  },
  gold: {
    50: "#fef9f0",
    100: "#fdf3e1",
    200: "#fbe7c3",
    300: "#f9dba5",
    400: "#f7cf87",
    500: "#D4A574", // Primary Gold
    600: "#b8915f",
    700: "#9c7d4a",
    800: "#806935",
    900: "#645520",
  },
  neutral: {
    50: "#ffffff",
    100: "#f8fafc",
    200: "#f1f5f9",
    300: "#e2e8f0",
    400: "#cbd5e1",
    500: "#94a3b8",
    600: "#64748b",
    700: "#475569",
    800: "#334155",
    900: "#1e293b",
    950: "#0f172a",
  },
  semantic: {
    success: {
      50: "#ecfdf5",
      500: "#10b981",
      700: "#047857",
    },
    warning: {
      50: "#fffbeb",
      500: "#f59e0b",
      700: "#b45309",
    },
    error: {
      50: "#fef2f2",
      500: "#ef4444",
      700: "#b91c1c",
    },
    info: {
      50: "#eff6ff",
      500: "#3b82f6",
      700: "#1d4ed8",
    },
  },
};

export const typography = {
  fontFamily: {
    sans: ["Inter", "system-ui", "sans-serif"],
    display: ["Poppins", "Inter", "system-ui", "sans-serif"],
    mono: ["JetBrains Mono", "Menlo", "Monaco", "monospace"],
  },
  fontSize: {
    xs: ["0.75rem", { lineHeight: "1rem" }],
    sm: ["0.875rem", { lineHeight: "1.25rem" }],
    base: ["1rem", { lineHeight: "1.5rem" }],
    lg: ["1.125rem", { lineHeight: "1.75rem" }],
    xl: ["1.25rem", { lineHeight: "1.75rem" }],
    "2xl": ["1.5rem", { lineHeight: "2rem" }],
    "3xl": ["1.875rem", { lineHeight: "2.25rem" }],
    "4xl": ["2.25rem", { lineHeight: "2.5rem" }],
    "5xl": ["3rem", { lineHeight: "1" }],
    "6xl": ["3.75rem", { lineHeight: "1" }],
    "7xl": ["4.5rem", { lineHeight: "1" }],
  },
  fontWeight: {
    thin: "100",
    extralight: "200",
    light: "300",
    normal: "400",
    medium: "500",
    semibold: "600",
    bold: "700",
    extrabold: "800",
    black: "900",
  },
};

export const spacing = {
  px: "1px",
  0: "0",
  0.5: "0.125rem", // 2px
  1: "0.25rem", // 4px
  1.5: "0.375rem", // 6px
  2: "0.5rem", // 8px
  2.5: "0.625rem", // 10px
  3: "0.75rem", // 12px
  3.5: "0.875rem", // 14px
  4: "1rem", // 16px
  5: "1.25rem", // 20px
  6: "1.5rem", // 24px
  7: "1.75rem", // 28px
  8: "2rem", // 32px
  9: "2.25rem", // 36px
  10: "2.5rem", // 40px
  11: "2.75rem", // 44px
  12: "3rem", // 48px
  14: "3.5rem", // 56px
  16: "4rem", // 64px
  20: "5rem", // 80px
  24: "6rem", // 96px
  28: "7rem", // 112px
  32: "8rem", // 128px
  36: "9rem", // 144px
  40: "10rem", // 160px
  44: "11rem", // 176px
  48: "12rem", // 192px
  52: "13rem", // 208px
  56: "14rem", // 224px
  60: "15rem", // 240px
  64: "16rem", // 256px
  72: "18rem", // 288px
  80: "20rem", // 320px
  96: "24rem", // 384px
};

export const borderRadius = {
  none: "0",
  sm: "0.125rem", // 2px
  DEFAULT: "0.5rem", // 8px
  md: "0.75rem", // 12px
  lg: "1rem", // 16px
  xl: "1.5rem", // 24px
  "2xl": "2rem", // 32px
  "3xl": "3rem", // 48px
  full: "9999px",
};

export const boxShadow = {
  sm: "0 1px 2px 0 rgb(0 0 0 / 0.05)",
  DEFAULT: "0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)",
  md: "0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)",
  lg: "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
  xl: "0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)",
  "2xl": "0 25px 50px -12px rgb(0 0 0 / 0.25)",
  inner: "inset 0 2px 4px 0 rgb(0 0 0 / 0.05)",
  none: "0 0 #0000",
  // Custom HODOS shadows
  "hodos-glow": "0 0 30px rgb(0 63 136 / 0.3)",
  "hodos-gold-glow": "0 0 30px rgb(212 165 116 / 0.3)",
  "hodos-card": "0 4px 20px rgb(0 0 0 / 0.08), 0 1px 3px rgb(0 0 0 / 0.1)",
};

export const animation = {
  none: "none",
  spin: "spin 1s linear infinite",
  ping: "ping 1s cubic-bezier(0, 0, 0.2, 1) infinite",
  pulse: "pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
  bounce: "bounce 1s infinite",
  // Custom HODOS animations
  "fade-in": "fade-in 0.5s ease-out",
  "fade-in-up": "fade-in-up 0.6s ease-out",
  "scale-in": "scale-in 0.3s ease-out",
  "slide-in-right": "slide-in-right 0.4s ease-out",
  "slide-in-left": "slide-in-left 0.4s ease-out",
  ripple: "ripple 0.6s linear",
  shimmer: "shimmer 2s linear infinite",
  float: "float 6s ease-in-out infinite",
  "glow-pulse": "glow-pulse 2s ease-in-out infinite alternate",
};

export const keyframes = {
  "fade-in": {
    "0%": { opacity: "0" },
    "100%": { opacity: "1" },
  },
  "fade-in-up": {
    "0%": { opacity: "0", transform: "translateY(20px)" },
    "100%": { opacity: "1", transform: "translateY(0)" },
  },
  "scale-in": {
    "0%": { opacity: "0", transform: "scale(0.9)" },
    "100%": { opacity: "1", transform: "scale(1)" },
  },
  "slide-in-right": {
    "0%": { opacity: "0", transform: "translateX(20px)" },
    "100%": { opacity: "1", transform: "translateX(0)" },
  },
  "slide-in-left": {
    "0%": { opacity: "0", transform: "translateX(-20px)" },
    "100%": { opacity: "1", transform: "translateX(0)" },
  },
  ripple: {
    "0%": { transform: "scale(0)", opacity: "1" },
    "100%": { transform: "scale(4)", opacity: "0" },
  },
  shimmer: {
    "0%": { backgroundPosition: "-200% 0" },
    "100%": { backgroundPosition: "200% 0" },
  },
  float: {
    "0%, 100%": { transform: "translateY(0px)" },
    "50%": { transform: "translateY(-10px)" },
  },
  "glow-pulse": {
    "0%": { boxShadow: "0 0 20px rgb(0 63 136 / 0.3)" },
    "100%": {
      boxShadow:
        "0 0 40px rgb(0 63 136 / 0.6), 0 0 60px rgb(212 165 116 / 0.3)",
    },
  },
};

export const zIndex = {
  auto: "auto",
  0: "0",
  10: "10",
  20: "20",
  30: "30",
  40: "40",
  50: "50",
  // Component-specific z-indices
  dropdown: "1000",
  sticky: "1010",
  fixed: "1020",
  "modal-backdrop": "1030",
  "modal-panel": "1040",
  popover: "1050",
  tooltip: "1060",
  notification: "1070",
};

export const breakpoints = {
  sm: "640px",
  md: "768px",
  lg: "1024px",
  xl: "1280px",
  "2xl": "1536px",
};

// Helper functions for consistent component styling
export const componentStyles = {
  card: {
    base: "bg-white dark:bg-neutral-800 border border-neutral-200 dark:border-neutral-700 rounded-md shadow-hodos-card",
    padding: "p-6",
    hover: "hover:shadow-lg transition-shadow duration-200",
  },
  button: {
    base: "inline-flex items-center justify-center rounded-md font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lapis-500 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
    sizes: {
      sm: "h-9 px-3 text-sm",
      md: "h-10 px-4 py-2",
      lg: "h-11 px-8 text-lg",
      xl: "h-12 px-10 text-xl",
    },
    variants: {
      primary: "bg-lapis-500 text-white hover:bg-lapis-600 active:bg-lapis-700",
      secondary: "bg-gold-500 text-white hover:bg-gold-600 active:bg-gold-700",
      outline:
        "border border-lapis-500 text-lapis-500 hover:bg-lapis-50 dark:hover:bg-lapis-950",
      ghost: "text-lapis-500 hover:bg-lapis-50 dark:hover:bg-lapis-950",
      destructive: "bg-red-500 text-white hover:bg-red-600 active:bg-red-700",
    },
  },
  input: {
    base: "flex h-10 w-full rounded-md border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-800 px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-neutral-500 dark:placeholder:text-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lapis-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
  },
};

// === QUANTUM DESIGN SYSTEM - REVOLUTIONARY 2030+ FEATURES ===

// Neural Network Colors - For AI suggestions and predictive UI
export const quantumColors = {
  neural: {
    primary: "#00E5FF", // Electric cyan - neural activation
    secondary: "#B39DDB", // Soft lavender - passive neural state
    synaptic: "#4FC3F7", // Light blue - data flow
    dendrite: "#81C784", // Organic green - growth patterns
    axon: "#FFB74D", // Warm amber - signal transmission
    background: "rgba(0, 229, 255, 0.1)",
    surface: "rgba(179, 157, 219, 0.05)",
  },

  holographic: {
    primary: "#E1F5FE", // Ice blue hologram
    secondary: "#F3E5F5", // Soft magenta reflection
    tertiary: "#E8F5E8", // Light green depth
    glass: "rgba(225, 245, 254, 0.1)",
    edge: "#00BCD4", // Sharp holographic edge
    particle: "#9C27B0", // Floating particles
    depth:
      "linear-gradient(45deg, rgba(0, 188, 212, 0.3), rgba(156, 39, 176, 0.2))",
  },

  quantum: {
    superposition: "#FF6B9D", // Pink - multiple states at once
    entangled: "#4ECDC4", // Teal - connected states
    collapsed: "#45B7D1", // Blue - determined state
    coherent: "#96CEB4", // Green - stable quantum state
    decoherent: "#FFEAA7", // Yellow - losing quantum properties
    tunneling: "#DDA0DD", // Plum - quantum tunneling effect
  },

  spatial: {
    foreground: "#FFFFFF", // Pure white - closest elements
    nearField: "rgba(255, 255, 255, 0.9)",
    midField: "rgba(255, 255, 255, 0.7)",
    farField: "rgba(255, 255, 255, 0.5)",
    infinity: "rgba(255, 255, 255, 0.1)",
    boundary: "#00E5FF", // Spatial boundaries
  },

  darkMatter: {
    void: "#000000", // Pure black void
    shadow: "#0A0A0A", // Slightly visible shadow
    obsidian: "#1A1A1A", // Dark glass
    charcoal: "#2D2D2D", // Subtle charcoal
    smoke: "#404040", // Lighter smoke
    mist: "rgba(255, 255, 255, 0.1)",
  },
} as const;

// Neural Typography System
export const neuralTypography = {
  families: {
    primary: "var(--font-manrope)",
    display: "var(--font-cormorant)",
    mono: "var(--font-mono)",
    neural: '"SF Pro Display", system-ui',
    holographic: '"Inter Display", sans-serif',
  },

  sizes: {
    wizard: {
      xs: "0.75rem",
      sm: "0.875rem",
      base: "1rem",
      lg: "1.125rem",
      xl: "1.25rem",
      "2xl": "1.5rem",
      "3xl": "1.875rem",
      "4xl": "2.25rem",
    },
    expert: {
      xs: "0.625rem",
      sm: "0.75rem",
      base: "0.875rem",
      lg: "1rem",
      xl: "1.125rem",
      "2xl": "1.25rem",
      "3xl": "1.5rem",
      "4xl": "1.875rem",
    },
  },

  weights: {
    light: 300,
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    neural: 450, // Optimized weight for neural interfaces
  },
} as const;

// Quantum Spacing System
export const quantumSpacing = {
  quantum: {
    planck: "0.125rem",
    particle: "0.25rem",
    atom: "0.5rem",
    molecule: "1rem",
    cell: "1.5rem",
    tissue: "2rem",
    organ: "3rem",
    system: "4rem",
    cosmos: "6rem",
    universe: "8rem",
  },

  wizard: {
    xs: "0.5rem",
    sm: "1rem",
    md: "1.5rem",
    lg: "2rem",
    xl: "3rem",
    "2xl": "4rem",
  },

  expert: {
    xs: "0.25rem",
    sm: "0.5rem",
    md: "1rem",
    lg: "1.5rem",
    xl: "2rem",
    "2xl": "3rem",
  },
} as const;

// Holographic Effects
export const holographicEffects = {
  shadows: {
    neural: "0 0 20px rgba(0, 229, 255, 0.4), 0 0 40px rgba(0, 229, 255, 0.2)",
    quantum:
      "0 0 30px rgba(255, 107, 157, 0.3), 0 0 60px rgba(78, 205, 196, 0.2)",
    hologram:
      "0 8px 32px rgba(225, 245, 254, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.1)",
    depth: "0 12px 40px rgba(0, 0, 0, 0.15), 0 4px 12px rgba(0, 0, 0, 0.1)",
    spatial:
      "0 20px 60px rgba(0, 229, 255, 0.15), 0 8px 20px rgba(156, 39, 176, 0.1)",
  },

  glass: {
    light: "rgba(255, 255, 255, 0.1)",
    medium: "rgba(255, 255, 255, 0.15)",
    heavy: "rgba(255, 255, 255, 0.2)",
    neural: "rgba(0, 229, 255, 0.1)",
    quantum: "rgba(255, 107, 157, 0.08)",
  },

  blur: {
    light: "blur(8px)",
    medium: "blur(16px)",
    heavy: "blur(24px)",
    neural: "blur(12px)",
    holographic: "blur(20px)",
  },

  borders: {
    neural: "1px solid rgba(0, 229, 255, 0.3)",
    quantum: "1px solid rgba(255, 107, 157, 0.4)",
    holographic: "1px solid rgba(225, 245, 254, 0.2)",
    glass: "1px solid rgba(255, 255, 255, 0.1)",
    energy: "2px solid transparent",
  },
} as const;

// Neural Animations
export const neuralAnimations = {
  duration: {
    instant: "0ms",
    fast: "150ms",
    normal: "300ms",
    slow: "500ms",
    neural: "250ms",
    quantum: "400ms",
    spatial: "600ms",
  },

  easing: {
    linear: "linear",
    neural: "cubic-bezier(0.4, 0, 0.2, 1)",
    quantum: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
    holographic: "cubic-bezier(0.25, 0.46, 0.45, 0.94)",
    spatial: "cubic-bezier(0.19, 1, 0.22, 1)",
    bounce: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
  },

  keyframes: {
    neuralPulse: {
      "0%": { opacity: 0.6 },
      "50%": { opacity: 1 },
      "100%": { opacity: 0.6 },
    },
    quantumShift: {
      "0%": { transform: "translateX(0) scale(1)" },
      "25%": { transform: "translateX(-2px) scale(1.01)" },
      "75%": { transform: "translateX(2px) scale(0.99)" },
      "100%": { transform: "translateX(0) scale(1)" },
    },
    holographicGlow: {
      "0%": { boxShadow: "0 0 20px rgba(0, 229, 255, 0.2)" },
      "50%": { boxShadow: "0 0 40px rgba(0, 229, 255, 0.4)" },
      "100%": { boxShadow: "0 0 20px rgba(0, 229, 255, 0.2)" },
    },
    spatialFloat: {
      "0%": { transform: "translateY(0px) rotateX(0deg)" },
      "50%": { transform: "translateY(-8px) rotateX(2deg)" },
      "100%": { transform: "translateY(0px) rotateX(0deg)" },
    },
  },
} as const;

// Component States for Wizard/Expert Modes
export const componentStates = {
  wizard: {
    default: {
      background: holographicEffects.glass.light,
      border: holographicEffects.borders.glass,
      color: quantumColors.spatial.foreground,
    },
    hover: {
      background: holographicEffects.glass.medium,
      border: holographicEffects.borders.neural,
      color: quantumColors.neural.primary,
      transform: "translateY(-2px)",
      boxShadow: holographicEffects.shadows.neural,
    },
    active: {
      background: holographicEffects.glass.heavy,
      border: holographicEffects.borders.quantum,
      color: quantumColors.quantum.superposition,
      transform: "translateY(0px) scale(0.98)",
    },
    focus: {
      outline: `2px solid ${quantumColors.neural.primary}`,
      outlineOffset: "2px",
    },
  },

  expert: {
    default: {
      background: "rgba(0, 0, 0, 0.6)",
      border: "1px solid rgba(255, 255, 255, 0.1)",
      color: quantumColors.spatial.nearField,
    },
    hover: {
      background: "rgba(0, 0, 0, 0.8)",
      border: `1px solid ${quantumColors.neural.primary}`,
      color: quantumColors.spatial.foreground,
    },
    active: {
      background: "rgba(0, 229, 255, 0.1)",
      border: `1px solid ${quantumColors.neural.primary}`,
      color: quantumColors.neural.primary,
    },
    focus: {
      outline: `1px solid ${quantumColors.neural.synaptic}`,
      outlineOffset: "1px",
    },
  },
} as const;

// Enhanced Breakpoints for Spatial Computing
export const quantumBreakpoints = {
  mobile: "390px",
  tablet: "768px",
  desktop: "1024px",
  wide: "1440px",
  ultra: "1920px",
  spatial: "2560px",
  holographic: "3840px",

  containers: {
    wizard: { sm: "600px", md: "900px", lg: "1200px", xl: "1400px" },
    expert: { sm: "800px", md: "1200px", lg: "1600px", xl: "1920px" },
  },
} as const;

// Accessibility Features
export const accessibilityFeatures = {
  neural: {
    focusIndicator: `2px solid ${quantumColors.neural.primary}`,
    screenReaderText: {
      position: "absolute",
      width: "1px",
      height: "1px",
      padding: "0",
      margin: "-1px",
      overflow: "hidden",
      clip: "rect(0, 0, 0, 0)",
      whiteSpace: "nowrap",
      border: "0",
    },
  },

  highContrast: {
    background: "#000000",
    foreground: "#FFFFFF",
    accent: "#00FF00",
    warning: "#FFFF00",
    error: "#FF0000",
  },

  reducedMotion: {
    transition: "none",
    animation: "none",
    transform: "none",
  },
} as const;

// Utility Functions
export const designUtils = {
  getTokens: (mode: "wizard" | "expert") => ({
    spacing: quantumSpacing[mode],
    typography: neuralTypography.sizes[mode],
    states: componentStates[mode],
  }),

  generateCSSVars: () => {
    const cssVars: Record<string, string> = {};

    Object.entries(quantumColors.neural).forEach(([key, value]) => {
      cssVars[`--neural-${key}`] = value;
    });

    Object.entries(quantumSpacing.quantum).forEach(([key, value]) => {
      cssVars[`--quantum-${key}`] = value;
    });

    return cssVars;
  },

  mediaQuery: (
    breakpoint: Exclude<keyof typeof quantumBreakpoints, "containers">,
  ) => `@media (min-width: ${quantumBreakpoints[breakpoint]})`,

  createKeyframes: (
    name: string,
    frames: Record<string, Record<string, string>>,
  ) => ({
    [`@keyframes ${name}`]: frames,
  }),
} as const;

// Complete Quantum Design System Export
export const quantumDesignSystem = {
  colors: quantumColors,
  typography: neuralTypography,
  spacing: quantumSpacing,
  effects: holographicEffects,
  animations: neuralAnimations,
  states: componentStates,
  breakpoints: quantumBreakpoints,
  accessibility: accessibilityFeatures,
  utils: designUtils,
} as const;

// Type Definitions
export type QuantumColors = typeof quantumColors;
export type NeuralTypography = typeof neuralTypography;
export type QuantumSpacing = typeof quantumSpacing;
export type HolographicEffects = typeof holographicEffects;
export type ComponentStates = typeof componentStates;
export type UserMode = "wizard" | "expert";

// Legacy type exports
export type ColorScale = typeof colors.lapis;
export type SpacingScale = typeof spacing;
export type BorderRadiusScale = typeof borderRadius;
