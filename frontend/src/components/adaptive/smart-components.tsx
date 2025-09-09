"use client";

/**
 * HODOS Adaptive Smart Components - Revolutionary UI Components that Adapt to User Expertise
 *
 * Features:
 * - Automatic complexity adjustment based on wizard/expert mode
 * - Contextual information density scaling
 * - Progressive disclosure of advanced features
 * - Neural interface micro-interactions
 * - Predictive UI suggestions
 * - Spatial awareness and 3D interactions
 */

import React, { useState, useCallback, useMemo, useRef } from "react";
import { useMode, useAdaptiveTokens } from "@/contexts/mode-context";
import {
  quantumColors,
  holographicEffects,
  neuralAnimations,
} from "@/lib/design-tokens";
import {
  ChevronDown,
  ChevronRight,
  Settings,
  Sparkles,
  HelpCircle,
  TrendingUp,
  Activity,
  Target,
} from "lucide-react";

// === ADAPTIVE BUTTON COMPONENT ===

interface AdaptiveButtonProps {
  children: React.ReactNode;
  onClick?: () => void;
  variant?: "primary" | "secondary" | "neural" | "quantum";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  disabled?: boolean;
  icon?: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  tooltip?: string;
  className?: string;
}

export function AdaptiveButton({
  children,
  onClick,
  variant = "primary",
  size = "md",
  loading = false,
  disabled = false,
  icon: Icon,
  tooltip,
  className = "",
}: AdaptiveButtonProps) {
  const { mode, spatialPreferences } = useMode();
  const tokens = useAdaptiveTokens();
  const [isHovered, setIsHovered] = useState(false);
  const [isPressed, setIsPressed] = useState(false);

  const buttonStyles = useMemo(() => {
    const variants = {
      primary: {
        background:
          mode === "wizard"
            ? `linear-gradient(135deg, ${quantumColors.neural.primary}, ${quantumColors.neural.synaptic})`
            : quantumColors.neural.primary,
        color: "#FFFFFF",
        border: holographicEffects.borders.neural,
      },
      secondary: {
        background: holographicEffects.glass.medium,
        color: quantumColors.spatial.foreground,
        border: holographicEffects.borders.glass,
      },
      neural: {
        background: holographicEffects.glass.neural,
        color: quantumColors.neural.primary,
        border: holographicEffects.borders.neural,
      },
      quantum: {
        background: `linear-gradient(45deg, ${quantumColors.quantum.superposition}, ${quantumColors.quantum.entangled})`,
        color: "#FFFFFF",
        border: holographicEffects.borders.quantum,
      },
    };

    const sizes = {
      sm: {
        padding: mode === "wizard" ? "8px 16px" : "6px 12px",
        fontSize: tokens.typography.sm,
        height: mode === "wizard" ? "36px" : "32px",
      },
      md: {
        padding: mode === "wizard" ? "12px 24px" : "10px 20px",
        fontSize: tokens.typography.base,
        height: mode === "wizard" ? "44px" : "40px",
      },
      lg: {
        padding: mode === "wizard" ? "16px 32px" : "14px 28px",
        fontSize: tokens.typography.lg,
        height: mode === "wizard" ? "52px" : "48px",
      },
    };

    return {
      ...variants[variant],
      ...sizes[size],
      transform: `translateZ(${spatialPreferences.preferredDepth * (isPressed ? -2 : isHovered ? 4 : 0)}px) ${
        isPressed ? "scale(0.98)" : isHovered ? "scale(1.02)" : "scale(1)"
      }`,
      boxShadow: isHovered
        ? holographicEffects.shadows.neural
        : holographicEffects.shadows.depth,
      transition: `all ${neuralAnimations.duration.neural} ${neuralAnimations.easing.neural}`,
      opacity: disabled ? 0.5 : 1,
      cursor: disabled ? "not-allowed" : "pointer",
    };
  }, [
    variant,
    size,
    mode,
    tokens,
    spatialPreferences,
    isHovered,
    isPressed,
    disabled,
  ]);

  return (
    <button
      className={`
        relative rounded-xl font-medium flex items-center justify-center space-x-2 
        overflow-hidden transition-all duration-200 ${className}
      `}
      style={buttonStyles}
      onClick={onClick}
      disabled={disabled || loading}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => {
        setIsHovered(false);
        setIsPressed(false);
      }}
      onMouseDown={() => setIsPressed(true)}
      onMouseUp={() => setIsPressed(false)}
      title={tooltip}
    >
      {/* Neural pulse effect for active states */}
      {isHovered && spatialPreferences.holographicEnabled && (
        <div
          className="absolute inset-0 animate-pulse"
          style={{
            background: `radial-gradient(circle at center, ${quantumColors.neural.primary}20, transparent 70%)`,
            mixBlendMode: "overlay",
          }}
        />
      )}

      {loading ? (
        <div className="flex items-center space-x-2">
          <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
          <span>Processing...</span>
        </div>
      ) : (
        <>
          {Icon && <Icon className="w-5 h-5" />}
          <span>{children}</span>
          {mode === "expert" && variant === "primary" && (
            <Sparkles className="w-4 h-4 opacity-70" />
          )}
        </>
      )}
    </button>
  );
}

// === ADAPTIVE CARD COMPONENT ===

interface AdaptiveCardProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  icon?: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  actions?: React.ReactNode;
  expandable?: boolean;
  className?: string;
  variant?: "default" | "neural" | "quantum";
  data?: Record<string, string | number | boolean>;
}

export function AdaptiveCard({
  children,
  title,
  subtitle,
  icon: Icon,
  actions,
  expandable = false,
  className = "",
  variant = "default",
  data,
}: AdaptiveCardProps) {
  const { mode, spatialPreferences } = useMode();
  const tokens = useAdaptiveTokens();
  const [isExpanded, setIsExpanded] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  const cardStyles = useMemo(() => {
    const variants = {
      default: {
        background: holographicEffects.glass.light,
        border: holographicEffects.borders.glass,
      },
      neural: {
        background: holographicEffects.glass.neural,
        border: holographicEffects.borders.neural,
        boxShadow: holographicEffects.shadows.neural,
      },
      quantum: {
        background: holographicEffects.glass.quantum,
        border: holographicEffects.borders.quantum,
        boxShadow: holographicEffects.shadows.quantum,
      },
    };

    return {
      ...variants[variant],
      transform: `translateZ(${spatialPreferences.preferredDepth * (isHovered ? 6 : 2)}px)`,
      transition: `all ${neuralAnimations.duration.quantum} ${neuralAnimations.easing.quantum}`,
      backdropFilter: holographicEffects.blur.light,
    };
  }, [variant, spatialPreferences, isHovered]);

  return (
    <div
      className={`relative rounded-xl overflow-hidden ${className}`}
      style={cardStyles}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Header */}
      {(title || Icon || actions) && (
        <div
          className={`flex items-center justify-between ${tokens.spacing.lg}`}
        >
          <div className="flex items-center space-x-3">
            {Icon && (
              <div
                className="p-2 rounded-lg"
                style={{
                  background: holographicEffects.glass.medium,
                  color: quantumColors.neural.primary,
                }}
              >
                <Icon className="w-5 h-5" />
              </div>
            )}
            <div>
              {title && (
                <h3
                  className={`${mode === "wizard" ? "text-lg" : "text-base"} font-semibold`}
                  style={{ color: quantumColors.neural.primary }}
                >
                  {title}
                </h3>
              )}
              {subtitle && <p className="text-sm opacity-70">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center space-x-2">
            {mode === "expert" && data && (
              <div className="text-xs opacity-60">
                {Object.keys(data).length} fields
              </div>
            )}
            {actions}
            {expandable && (
              <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="p-1 rounded-lg hover:bg-white/10 transition-colors"
              >
                {isExpanded ? (
                  <ChevronDown className="w-4 h-4" />
                ) : (
                  <ChevronRight className="w-4 h-4" />
                )}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Content */}
      <div className={tokens.spacing.lg}>
        {children}

        {/* Expert mode additional data */}
        {mode === "expert" && isExpanded && data && (
          <div className="mt-4 pt-4 border-t border-opacity-20">
            <div className="grid grid-cols-2 gap-3 text-sm">
              {Object.entries(data).map(([key, value]) => (
                <div key={key}>
                  <span className="opacity-60">{key}:</span>
                  <span className="ml-2 font-medium">{String(value)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Holographic border effect */}
      {spatialPreferences.holographicEnabled && isHovered && (
        <div
          className="absolute inset-0 pointer-events-none rounded-xl"
          style={{
            border: `1px solid ${quantumColors.holographic.edge}`,
            boxShadow: `inset 0 0 20px ${quantumColors.holographic.primary}20`,
          }}
        />
      )}
    </div>
  );
}

// === ADAPTIVE DATA DISPLAY ===

interface AdaptiveDataDisplayProps {
  data: Array<{
    label: string;
    value: string | number;
    trend?: number;
    critical?: boolean;
    description?: string;
  }>;
  title?: string;
  variant?: "minimal" | "detailed" | "neural";
  className?: string;
}

export function AdaptiveDataDisplay({
  data,
  title,
  variant = "minimal",
  className = "",
}: AdaptiveDataDisplayProps) {
  const { mode } = useMode();
  const _tokens = useAdaptiveTokens();

  // Automatically adjust variant based on mode if not specified
  const effectiveVariant =
    mode === "wizard"
      ? "minimal"
      : variant === "minimal"
        ? "detailed"
        : variant;

  return (
    <div className={`space-y-4 ${className}`}>
      {title && (
        <h3
          className={`${mode === "wizard" ? "text-xl" : "text-lg"} font-semibold`}
          style={{ color: quantumColors.neural.primary }}
        >
          {title}
        </h3>
      )}

      <div
        className={`grid gap-4 ${
          mode === "wizard" ? "grid-cols-1" : "grid-cols-2 lg:grid-cols-3"
        }`}
      >
        {data.map((item, index) => (
          <AdaptiveCard
            key={index}
            variant={item.critical ? "quantum" : "default"}
            className="transition-all duration-200"
          >
            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm opacity-70 mb-1">{item.label}</div>
                <div
                  className={`${mode === "wizard" ? "text-2xl" : "text-xl"} font-bold`}
                  style={{
                    color: item.critical
                      ? quantumColors.quantum.superposition
                      : quantumColors.neural.primary,
                  }}
                >
                  {item.value}
                </div>
                {mode === "expert" && item.description && (
                  <div className="text-xs opacity-60 mt-1">
                    {item.description}
                  </div>
                )}
              </div>

              {item.trend && effectiveVariant !== "minimal" && (
                <div
                  className={`flex items-center ${
                    item.trend > 0 ? "text-green-500" : "text-red-500"
                  }`}
                >
                  <TrendingUp
                    className={`w-4 h-4 ${item.trend < 0 ? "rotate-180" : ""}`}
                  />
                  <span className="text-sm ml-1">{Math.abs(item.trend)}%</span>
                </div>
              )}
            </div>

            {effectiveVariant === "neural" && (
              <div className="mt-3 pt-3 border-t border-opacity-20">
                <div
                  className="h-2 rounded-full"
                  style={{ background: holographicEffects.glass.light }}
                >
                  <div
                    className="h-full rounded-full transition-all duration-1000"
                    style={{
                      width: `${Math.min(100, Math.abs(Number(item.value)) || 50)}%`,
                      background: item.critical
                        ? quantumColors.quantum.superposition
                        : quantumColors.neural.primary,
                    }}
                  />
                </div>
              </div>
            )}
          </AdaptiveCard>
        ))}
      </div>
    </div>
  );
}

// === ADAPTIVE FORM COMPONENT ===

interface AdaptiveFormProps {
  children: React.ReactNode;
  title?: string;
  onSubmit?: (data: FormData) => void;
  className?: string;
  showAdvancedOptions?: boolean;
}

export function AdaptiveForm({
  children,
  title,
  onSubmit,
  className = "",
  showAdvancedOptions = false,
}: AdaptiveFormProps) {
  const { mode } = useMode();
  const _tokens = useAdaptiveTokens();
  const [showAdvanced, setShowAdvanced] = useState(showAdvancedOptions);

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (onSubmit) {
      const formData = new FormData(e.currentTarget);
      onSubmit(formData);
    }
  };

  return (
    <form onSubmit={handleSubmit} className={`space-y-6 ${className}`}>
      {title && (
        <h2
          className={`${mode === "wizard" ? "text-2xl" : "text-xl"} font-bold`}
          style={{ color: quantumColors.neural.primary }}
        >
          {title}
        </h2>
      )}

      <div className={`space-y-${mode === "wizard" ? "6" : "4"}`}>
        {children}
      </div>

      {/* Advanced options toggle for expert mode */}
      {mode === "expert" && (
        <div className="border-t border-opacity-20 pt-4">
          <button
            type="button"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="flex items-center space-x-2 text-sm opacity-70 hover:opacity-100 transition-opacity"
          >
            <Settings className="w-4 h-4" />
            <span>Advanced Options</span>
            {showAdvanced ? (
              <ChevronDown className="w-4 h-4" />
            ) : (
              <ChevronRight className="w-4 h-4" />
            )}
          </button>

          {showAdvanced && (
            <div
              className="mt-4 p-4 rounded-lg"
              style={{ background: holographicEffects.glass.light }}
            >
              <div className="text-sm opacity-80">
                Advanced configuration options would appear here based on the
                specific form context.
              </div>
            </div>
          )}
        </div>
      )}
    </form>
  );
}

// === CONTEXTUAL HELP COMPONENT ===

interface ContextualHelpProps {
  content: string;
  title?: string;
  position?: "top" | "bottom" | "left" | "right";
  trigger?: "hover" | "click";
  className?: string;
}

export function ContextualHelp({
  content,
  title,
  position = "top",
  trigger = "hover",
  className = "",
}: ContextualHelpProps) {
  const { mode } = useMode();
  const [isVisible, setIsVisible] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const timeoutRef = useRef<NodeJS.Timeout>();

  const showHelp = useCallback(() => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    setIsVisible(true);
  }, []);

  const hideHelp = useCallback(() => {
    timeoutRef.current = setTimeout(() => {
      setIsVisible(false);
    }, 200);
  }, []);

  const handleMouseEnter = () => {
    setIsHovered(true);
    if (trigger === "hover") showHelp();
  };

  const handleMouseLeave = () => {
    setIsHovered(false);
    if (trigger === "hover") hideHelp();
  };

  const handleClick = () => {
    if (trigger === "click") {
      setIsVisible(!isVisible);
    }
  };

  // Don't show help in expert mode unless explicitly requested
  if (mode === "expert" && trigger === "hover") {
    return null;
  }

  return (
    <div className={`relative inline-block ${className}`}>
      <button
        type="button"
        className={`
          p-1 rounded-full transition-all duration-200
          ${isHovered ? "scale-110" : "scale-100"}
        `}
        style={{
          background: isHovered
            ? holographicEffects.glass.medium
            : holographicEffects.glass.light,
          color: quantumColors.neural.primary,
        }}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
        onClick={handleClick}
      >
        <HelpCircle className="w-4 h-4" />
      </button>

      {isVisible && (
        <div
          className={`
            absolute z-50 p-3 rounded-lg shadow-lg max-w-xs
            ${position === "top" ? "bottom-full mb-2" : ""}
            ${position === "bottom" ? "top-full mt-2" : ""}
            ${position === "left" ? "right-full mr-2" : ""}
            ${position === "right" ? "left-full ml-2" : ""}
          `}
          style={{
            background: holographicEffects.glass.medium,
            border: holographicEffects.borders.glass,
            backdropFilter: holographicEffects.blur.medium,
            boxShadow: holographicEffects.shadows.depth,
          }}
          onMouseEnter={showHelp}
          onMouseLeave={hideHelp}
        >
          {title && (
            <div
              className="font-semibold text-sm mb-2"
              style={{ color: quantumColors.neural.primary }}
            >
              {title}
            </div>
          )}
          <div className="text-sm opacity-90">{content}</div>
        </div>
      )}
    </div>
  );
}

// === SMART METRIC COMPONENT ===

interface SmartMetricProps {
  label: string;
  value: number | string;
  unit?: string;
  trend?: number;
  target?: number;
  critical?: boolean;
  showDetails?: boolean;
  className?: string;
}

export function SmartMetric({
  label,
  value,
  unit,
  trend,
  target,
  critical = false,
  showDetails = false,
  className = "",
}: SmartMetricProps) {
  const { mode, spatialPreferences } = useMode();
  const [isHovered, setIsHovered] = useState(false);

  const numericValue =
    typeof value === "number" ? value : parseFloat(value.toString()) || 0;
  const targetPercentage = target
    ? Math.min(100, (numericValue / target) * 100)
    : 0;

  return (
    <div
      className={`
        relative p-4 rounded-xl transition-all duration-300 cursor-pointer
        ${className}
      `}
      style={{
        background: critical
          ? holographicEffects.glass.quantum
          : holographicEffects.glass.neural,
        border: critical
          ? holographicEffects.borders.quantum
          : holographicEffects.borders.neural,
        transform: `translateZ(${spatialPreferences.preferredDepth * (isHovered ? 4 : 1)}px)`,
        boxShadow: isHovered
          ? holographicEffects.shadows.neural
          : holographicEffects.shadows.depth,
      }}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm opacity-70">{label}</span>
        {critical && <Target className="w-4 h-4 text-red-400" />}
      </div>

      <div className="flex items-center space-x-2">
        <span
          className={`${mode === "wizard" ? "text-2xl" : "text-xl"} font-bold`}
          style={{
            color: critical
              ? quantumColors.quantum.superposition
              : quantumColors.neural.primary,
          }}
        >
          {value}
        </span>
        {unit && <span className="text-sm opacity-60">{unit}</span>}
        {trend !== undefined && (
          <div
            className={`flex items-center ${trend > 0 ? "text-green-400" : "text-red-400"}`}
          >
            <Activity className={`w-4 h-4 ${trend < 0 ? "rotate-180" : ""}`} />
            <span className="text-xs ml-1">{Math.abs(trend)}%</span>
          </div>
        )}
      </div>

      {/* Progress bar for targets */}
      {mode === "expert" && target && (showDetails || isHovered) && (
        <div className="mt-3">
          <div className="flex justify-between text-xs opacity-60 mb-1">
            <span>Progress</span>
            <span>{targetPercentage.toFixed(0)}%</span>
          </div>
          <div
            className="h-1.5 rounded-full"
            style={{ background: holographicEffects.glass.light }}
          >
            <div
              className="h-full rounded-full transition-all duration-1000"
              style={{
                width: `${targetPercentage}%`,
                background:
                  targetPercentage >= 100
                    ? quantumColors.quantum.coherent
                    : quantumColors.neural.primary,
              }}
            />
          </div>
        </div>
      )}

      {/* Holographic glow for critical metrics */}
      {critical && spatialPreferences.holographicEnabled && (
        <div
          className="absolute inset-0 pointer-events-none rounded-xl animate-pulse"
          style={{
            background: `radial-gradient(circle at center, ${quantumColors.quantum.superposition}20, transparent 70%)`,
            mixBlendMode: "overlay",
          }}
        />
      )}
    </div>
  );
}

// === EXPORTS ===

export {
  AdaptiveButton,
  AdaptiveCard,
  AdaptiveDataDisplay,
  AdaptiveForm,
  ContextualHelp,
  SmartMetric,
};
