"use client";

/**
 * HODOS Quantum Layout System - Revolutionary Layout Architecture
 *
 * Features:
 * - Holographic containers with glass morphism
 * - Quantum state transitions and animations
 * - Spatial computing with 3D positioning
 * - Adaptive layouts for wizard/expert modes
 * - Neural interface micro-interactions
 * - Predictive layout adjustments
 * - Immersive depth and layering
 */

import React, {
  useState,
  useEffect,
  useRef,
  useCallback,
  useMemo,
} from "react";
import {
  useMode,
  useAdaptiveTokens,
  useModeTransition,
} from "@/contexts/mode-context";
import {
  quantumColors,
  holographicEffects,
  neuralAnimations,
  quantumSpacing,
  componentStates,
} from "@/lib/design-tokens";

// === LAYOUT TYPES ===

interface QuantumContainerProps {
  children: React.ReactNode;
  variant?: "glass" | "neural" | "quantum" | "spatial";
  depth?: number;
  interactive?: boolean;
  adaptive?: boolean;
  className?: string;
  id?: string;
  onClick?: () => void;
  onHover?: (isHovered: boolean) => void;
}

interface QuantumGridProps {
  children: React.ReactNode;
  columns?: number;
  gap?: "sm" | "md" | "lg" | "quantum";
  adaptive?: boolean;
  className?: string;
}

interface QuantumPageProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  breadcrumbs?: Array<{ label: string; href?: string }>;
  actions?: React.ReactNode;
  className?: string;
  layout?: "default" | "wide" | "narrow" | "spatial";
}

interface SpatialLayerProps {
  children: React.ReactNode;
  z: number;
  parallax?: boolean;
  interactive?: boolean;
  className?: string;
}

// === QUANTUM CONTAINER COMPONENT ===

export function QuantumContainer({
  children,
  variant = "glass",
  depth = 0,
  interactive = false,
  adaptive = true,
  className = "",
  id,
  onClick,
  onHover,
}: QuantumContainerProps) {
  const { mode, spatialPreferences } = useMode();
  const tokens = useAdaptiveTokens();
  const { isTransitioning, progress } = useModeTransition();

  const [isHovered, setIsHovered] = useState(false);
  const [isActive, setIsActive] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  // Dynamic styles based on variant and mode
  const containerStyles = useMemo(() => {
    const baseDepth = spatialPreferences.preferredDepth * (depth + 1);
    const hoverDepth = interactive ? baseDepth + 8 : baseDepth;
    const activeDepth = interactive ? baseDepth - 4 : baseDepth;

    const variantStyles = {
      glass: {
        background: holographicEffects.glass.light,
        border: holographicEffects.borders.glass,
        backdropFilter: holographicEffects.blur.light,
      },
      neural: {
        background: holographicEffects.glass.neural,
        border: holographicEffects.borders.neural,
        backdropFilter: holographicEffects.blur.neural,
        boxShadow: holographicEffects.shadows.neural,
      },
      quantum: {
        background: holographicEffects.glass.quantum,
        border: holographicEffects.borders.quantum,
        backdropFilter: holographicEffects.blur.medium,
        boxShadow: holographicEffects.shadows.quantum,
      },
      spatial: {
        background: `linear-gradient(135deg, ${holographicEffects.glass.light}, ${holographicEffects.glass.medium})`,
        border: holographicEffects.borders.holographic,
        backdropFilter: holographicEffects.blur.holographic,
        boxShadow: holographicEffects.shadows.spatial,
      },
    };

    const currentState = isActive ? "active" : isHovered ? "hover" : "default";
    const modeStates = adaptive
      ? componentStates[mode]
      : componentStates.wizard;
    const stateStyles = modeStates[currentState as keyof typeof modeStates];

    return {
      ...variantStyles[variant],
      ...stateStyles,
      transform: `translateZ(${isActive ? activeDepth : isHovered ? hoverDepth : baseDepth}px) ${stateStyles.transform || ""}`,
      transition: `all ${neuralAnimations.duration.quantum} ${neuralAnimations.easing.quantum}`,
      opacity: isTransitioning ? 0.8 + progress * 0.2 : 1,
    };
  }, [
    variant,
    mode,
    depth,
    isHovered,
    isActive,
    interactive,
    adaptive,
    spatialPreferences,
    isTransitioning,
    progress,
  ]);

  // Handle interactions
  const handleMouseEnter = useCallback(() => {
    if (interactive) {
      setIsHovered(true);
      onHover?.(true);
    }
  }, [interactive, onHover]);

  const handleMouseLeave = useCallback(() => {
    if (interactive) {
      setIsHovered(false);
      setIsActive(false);
      onHover?.(false);
    }
  }, [interactive, onHover]);

  const handleMouseDown = useCallback(() => {
    if (interactive) {
      setIsActive(true);
    }
  }, [interactive]);

  const handleMouseUp = useCallback(() => {
    if (interactive) {
      setIsActive(false);
    }
  }, [interactive]);

  const handleClick = useCallback(() => {
    onClick?.();
  }, [onClick]);

  return (
    <div
      ref={containerRef}
      id={id}
      className={`
        relative rounded-xl overflow-hidden
        ${interactive ? "cursor-pointer select-none" : ""}
        ${adaptive ? tokens.spacing.md : quantumSpacing.quantum.molecule}
        ${className}
      `}
      style={containerStyles}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      onClick={handleClick}
    >
      {/* Neural glow effect for active states */}
      {isActive && spatialPreferences.holographicEnabled && (
        <div
          className="absolute inset-0 pointer-events-none animate-pulse"
          style={{
            background: `radial-gradient(circle at center, ${quantumColors.neural.primary}20, transparent 70%)`,
            mixBlendMode: "overlay",
          }}
        />
      )}

      {/* Particle effects for enhanced spatial awareness */}
      {spatialPreferences.particleEffects && isHovered && (
        <div className="absolute inset-0 pointer-events-none overflow-hidden">
          <div
            className="absolute top-0 left-0 w-full h-full opacity-30 animate-pulse"
            style={{
              background: `conic-gradient(from 0deg at 50% 50%, ${quantumColors.holographic.primary}00, ${quantumColors.holographic.primary}40, ${quantumColors.holographic.primary}00)`,
              animation: `${neuralAnimations.keyframes.holographicGlow} 3s ease-in-out infinite`,
            }}
          />
        </div>
      )}

      {/* Content with proper spacing */}
      <div
        className={`relative z-10 ${adaptive ? tokens.spacing.lg : quantumSpacing.quantum.tissue}`}
      >
        {children}
      </div>
    </div>
  );
}

// === QUANTUM GRID COMPONENT ===

export function QuantumGrid({
  children,
  columns = 0,
  gap = "md",
  adaptive = true,
  className = "",
}: QuantumGridProps) {
  const { mode } = useMode();
  const tokens = useAdaptiveTokens();

  const gridStyles = useMemo(() => {
    const gapSizes = {
      sm: adaptive ? tokens.spacing.sm : quantumSpacing.quantum.particle,
      md: adaptive ? tokens.spacing.md : quantumSpacing.quantum.atom,
      lg: adaptive ? tokens.spacing.lg : quantumSpacing.quantum.molecule,
      quantum: quantumSpacing.quantum.cell,
    };

    const responsiveColumns = columns > 0 ? columns : mode === "wizard" ? 1 : 2;

    return {
      display: "grid",
      gridTemplateColumns: `repeat(${responsiveColumns}, 1fr)`,
      gap: gapSizes[gap],
      transition: `all ${neuralAnimations.duration.spatial} ${neuralAnimations.easing.spatial}`,
    };
  }, [columns, gap, mode, adaptive, tokens]);

  return (
    <div className={`quantum-grid ${className}`} style={gridStyles}>
      {children}
    </div>
  );
}

// === SPATIAL LAYER COMPONENT ===

export function SpatialLayer({
  children,
  z,
  parallax = false,
  interactive = true,
  className = "",
}: SpatialLayerProps) {
  const { spatialPreferences } = useMode();
  const [scrollY, setScrollY] = useState(0);

  // Parallax effect
  useEffect(() => {
    if (!parallax) return;

    const handleScroll = () => {
      setScrollY(window.scrollY);
    };

    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, [parallax]);

  const layerStyles = useMemo(() => {
    const baseZ = z * spatialPreferences.preferredDepth * 10;
    const parallaxOffset = parallax ? scrollY * (z * 0.1) : 0;

    return {
      position: "relative" as const,
      transform: `translateZ(${baseZ}px) translateY(${parallaxOffset}px)`,
      zIndex: Math.floor(z * 10),
      pointerEvents: interactive ? "auto" : "none",
      transition: parallax
        ? "none"
        : `transform ${neuralAnimations.duration.spatial} ${neuralAnimations.easing.spatial}`,
    };
  }, [z, spatialPreferences.preferredDepth, parallax, scrollY, interactive]);

  return (
    <div className={`spatial-layer ${className}`} style={layerStyles}>
      {children}
    </div>
  );
}

// === QUANTUM PAGE LAYOUT ===

export function QuantumPage({
  children,
  title,
  subtitle,
  breadcrumbs,
  actions,
  className = "",
  layout = "default",
}: QuantumPageProps) {
  const { mode, spatialPreferences } = useMode();
  const tokens = useAdaptiveTokens();
  const { isTransitioning } = useModeTransition();

  const layoutStyles = useMemo(() => {
    const layouts = {
      default: mode === "wizard" ? "max-w-4xl" : "max-w-6xl",
      wide: "max-w-7xl",
      narrow: "max-w-2xl",
      spatial: "max-w-none",
    };

    return {
      containerClass: layouts[layout],
      maxWidth: layout === "spatial" ? "none" : undefined,
      perspective: spatialPreferences.holographicEnabled ? "2000px" : "none",
      transformStyle: "preserve-3d" as const,
    };
  }, [layout, mode, spatialPreferences.holographicEnabled]);

  return (
    <div
      className={`quantum-page min-h-screen transition-all duration-500 ${className}`}
      style={{
        paddingTop: mode === "wizard" ? tokens.spacing.xl : tokens.spacing.lg,
        paddingBottom: tokens.spacing.xl,
        opacity: isTransitioning ? 0.9 : 1,
      }}
    >
      <div
        className={`mx-auto px-6 ${layout !== "spatial" ? layoutStyles.maxWidth || "max-w-6xl" : ""}`}
        style={layoutStyles}
      >
        {/* Page Header */}
        {(title || breadcrumbs || actions) && (
          <SpatialLayer z={0.1} className="mb-8">
            <QuantumContainer variant="glass" adaptive className="p-6">
              {breadcrumbs && (
                <nav className="mb-4">
                  <ol className="flex items-center space-x-2 text-sm opacity-70">
                    {breadcrumbs.map((crumb, index) => (
                      <li key={index} className="flex items-center">
                        {index > 0 && <span className="mx-2">/</span>}
                        {crumb.href ? (
                          <a
                            href={crumb.href}
                            className="hover:opacity-100 transition-opacity"
                            style={{ color: quantumColors.neural.synaptic }}
                          >
                            {crumb.label}
                          </a>
                        ) : (
                          <span>{crumb.label}</span>
                        )}
                      </li>
                    ))}
                  </ol>
                </nav>
              )}

              <div className="flex items-center justify-between">
                <div>
                  {title && (
                    <h1
                      className={`${mode === "wizard" ? "text-3xl" : "text-2xl"} font-bold mb-2`}
                      style={{ color: quantumColors.neural.primary }}
                    >
                      {title}
                    </h1>
                  )}
                  {subtitle && <p className="opacity-80 text-lg">{subtitle}</p>}
                </div>

                {actions && (
                  <div className="flex items-center space-x-3">{actions}</div>
                )}
              </div>
            </QuantumContainer>
          </SpatialLayer>
        )}

        {/* Main Content */}
        <SpatialLayer z={0} className="relative">
          {children}
        </SpatialLayer>
      </div>

      {/* Ambient background effects */}
      {spatialPreferences.holographicEnabled && (
        <div className="fixed inset-0 pointer-events-none -z-10">
          <div
            className="absolute inset-0 opacity-5"
            style={{
              background: `radial-gradient(ellipse at top, ${quantumColors.neural.primary}, transparent 50%),
                          radial-gradient(ellipse at bottom right, ${quantumColors.quantum.entangled}, transparent 50%),
                          radial-gradient(ellipse at bottom left, ${quantumColors.quantum.superposition}, transparent 50%)`,
              animation: `${neuralAnimations.keyframes.spatialFloat} 20s ease-in-out infinite`,
            }}
          />
        </div>
      )}
    </div>
  );
}

// === QUANTUM SECTION COMPONENT ===

export function QuantumSection({
  children,
  title,
  description,
  variant = "default",
  className = "",
}: {
  children: React.ReactNode;
  title?: string;
  description?: string;
  variant?: "default" | "featured" | "compact";
  className?: string;
}) {
  const { mode } = useMode();
  const tokens = useAdaptiveTokens();

  const sectionSpacing = {
    default: mode === "wizard" ? tokens.spacing.xl : tokens.spacing.lg,
    featured: tokens.spacing["2xl"],
    compact: tokens.spacing.md,
  };

  return (
    <section
      className={`quantum-section ${className}`}
      style={{ marginBottom: sectionSpacing[variant] }}
    >
      {(title || description) && (
        <div className="mb-6">
          {title && (
            <h2
              className={`${mode === "wizard" ? "text-2xl" : "text-xl"} font-semibold mb-3`}
              style={{ color: quantumColors.neural.primary }}
            >
              {title}
            </h2>
          )}
          {description && <p className="opacity-80">{description}</p>}
        </div>
      )}

      <div className="quantum-section-content">{children}</div>
    </section>
  );
}

// === RESPONSIVE QUANTUM LAYOUT ===

export function ResponsiveQuantumLayout({
  children,
  sidebar,
  rightPanel,
  className = "",
}: {
  children: React.ReactNode;
  sidebar?: React.ReactNode;
  rightPanel?: React.ReactNode;
  className?: string;
}) {
  const { mode } = useMode();
  const tokens = useAdaptiveTokens();

  const layoutClass = useMemo(() => {
    if (!sidebar && !rightPanel) return "quantum-single-column";
    if (sidebar && rightPanel) return "quantum-three-column";
    return "quantum-two-column";
  }, [sidebar, rightPanel]);

  return (
    <div className={`${layoutClass} gap-6 ${className}`}>
      {sidebar && (
        <aside className="quantum-sidebar">
          <SpatialLayer z={0.2}>{sidebar}</SpatialLayer>
        </aside>
      )}

      <main className="quantum-main flex-1">
        <SpatialLayer z={0}>{children}</SpatialLayer>
      </main>

      {rightPanel && (
        <aside className="quantum-right-panel">
          <SpatialLayer z={0.1}>{rightPanel}</SpatialLayer>
        </aside>
      )}

      <style jsx>{`
        .quantum-single-column {
          display: block;
        }

        .quantum-two-column {
          display: grid;
          grid-template-columns: ${mode === "wizard" ? "1fr" : "300px 1fr"};
          gap: ${tokens.spacing.lg};
        }

        .quantum-three-column {
          display: grid;
          grid-template-columns: ${mode === "wizard"
            ? "1fr"
            : "250px 1fr 300px"};
          gap: ${tokens.spacing.md};
        }

        @media (max-width: 768px) {
          .quantum-two-column,
          .quantum-three-column {
            grid-template-columns: 1fr;
          }

          .quantum-sidebar,
          .quantum-right-panel {
            order: 2;
          }

          .quantum-main {
            order: 1;
          }
        }
      `}</style>
    </div>
  );
}

// === EXPORT ALL COMPONENTS ===

export {
  QuantumContainer,
  QuantumGrid,
  SpatialLayer,
  QuantumPage,
  QuantumSection,
  ResponsiveQuantumLayout,
};
