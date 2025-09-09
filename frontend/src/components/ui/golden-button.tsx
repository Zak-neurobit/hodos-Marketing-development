"use client"

import * as React from "react"
import { cn } from "@/lib/utils"

interface GoldenButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "liquid-24k" | "obsidian" | "divine" | "marble" | "platinum"
  size?: "sm" | "md" | "lg" | "xl" | "divine"
  glow?: "divine" | "subtle" | "none"
  isLoading?: boolean
  icon?: React.ReactNode
  iconPosition?: "left" | "right"
  children: React.ReactNode
}

const GoldenButton = React.forwardRef<HTMLButtonElement, GoldenButtonProps>(
  ({ 
    className, 
    variant = "liquid-24k", 
    size = "md", 
    glow = "subtle",
    isLoading = false,
    icon,
    iconPosition = "left",
    children, 
    disabled,
    ...props 
  }, ref) => {
    const [mousePosition, setMousePosition] = React.useState({ x: 0, y: 0 })
    const [isHovered, setIsHovered] = React.useState(false)
    const buttonRef = React.useRef<HTMLButtonElement>(null)

    React.useEffect(() => {
      const button = buttonRef.current
      if (!button) return

      const handleMouseMove = (e: MouseEvent) => {
        const rect = button.getBoundingClientRect()
        const x = ((e.clientX - rect.left) / rect.width) * 100
        const y = ((e.clientY - rect.top) / rect.height) * 100
        setMousePosition({ x, y })
      }

      const handleMouseEnter = () => setIsHovered(true)
      const handleMouseLeave = () => setIsHovered(false)

      button.addEventListener('mousemove', handleMouseMove)
      button.addEventListener('mouseenter', handleMouseEnter)
      button.addEventListener('mouseleave', handleMouseLeave)
      
      return () => {
        button.removeEventListener('mousemove', handleMouseMove)
        button.removeEventListener('mouseenter', handleMouseEnter)
        button.removeEventListener('mouseleave', handleMouseLeave)
      }
    }, [])

    const baseClasses = `
      relative overflow-hidden font-heading font-semibold
      transition-all duration-[var(--duration-slow)] ease-[var(--ease-liquid)]
      focus:outline-none focus-visible:ring-4 focus-visible:ring-[hsl(var(--gold-24k)/0.4)]
      disabled:opacity-30 disabled:cursor-not-allowed disabled:transform-none
      transform-gpu backdrop-blur-sm
    `

    const sizeClasses = {
      sm: "px-6 py-2 text-sm min-h-[2.5rem]",
      md: "px-8 py-3 text-base min-h-[3rem]", 
      lg: "px-12 py-4 text-lg min-h-[3.5rem]",
      xl: "px-16 py-6 text-xl min-h-[4rem]",
      divine: "px-20 py-8 text-2xl min-h-[5rem] font-display"
    }

    const variantClasses = {
      "liquid-24k": "liquid-gold-24k text-[hsl(var(--obsidian))] border-0 rounded-full shadow-[var(--shadow-gold-halo)]",
      obsidian: "surface-obsidian text-[hsl(var(--gold-24k))] border border-[hsl(var(--gold-24k)/0.3)] rounded-xl hover:bg-[hsl(var(--gold-24k)/0.05)]",
      divine: "liquid-gold-24k breathing-divine text-[hsl(var(--obsidian))] border-2 border-[hsl(var(--gold-pure)/0.6)] rounded-full shadow-[var(--glow-gold-divine)]",
      marble: "surface-marble text-[hsl(var(--ivory))] border border-[hsl(var(--platinum)/0.3)] rounded-lg hover:shadow-[var(--glow-platinum)]",
      platinum: "bg-gradient-to-br from-[hsl(var(--platinum))] to-[hsl(var(--silver))] text-[hsl(var(--obsidian))] border-0 rounded-lg shadow-[var(--shadow-obsidian-soft)] hover:shadow-[var(--shadow-obsidian-medium)]"
    }

    const glowEffects = {
      divine: isHovered ? "shadow-[var(--glow-gold-divine)]" : "shadow-[var(--glow-gold-medium)]",
      subtle: isHovered ? "shadow-[var(--glow-gold-medium)]" : "shadow-[var(--glow-gold-subtle)]",
      none: ""
    }
    
    const glowEffect = glowEffects[glow]

    return (
      <button
        ref={ref}
        className={cn(
          baseClasses,
          sizeClasses[size],
          variantClasses[variant],
          glowEffect,
          isHovered && "transform scale-105",
          className
        )}
        disabled={disabled || isLoading}
        style={{
          '--mouse-x': `${mousePosition.x}%`,
          '--mouse-y': `${mousePosition.y}%`
        } as React.CSSProperties}
        {...props}
      >
        {/* Divine 24K Gold Fill Effect */}
        {variant === "liquid-24k" && (
          <div 
            className={cn(
              "absolute inset-0 opacity-0 transition-opacity duration-[var(--duration-luxurious)]",
              isHovered && "opacity-100"
            )}
            style={{
              background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, 
                hsl(var(--champagne)) 0%, 
                hsl(var(--gold-24k)) 20%, 
                hsl(var(--gold-pure)) 40%, 
                transparent 80%)`
            }}
          />
        )}

        {/* Divine Aura Effect */}
        {variant === "divine" && (
          <>
            <div 
              className={cn(
                "absolute inset-0 opacity-0 transition-opacity duration-[var(--duration-luxurious)]",
                isHovered && "opacity-70"
              )}
              style={{
                background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, 
                  hsl(var(--gold-pure) / 0.3) 0%, 
                  hsl(var(--gold-24k) / 0.2) 30%, 
                  transparent 70%)`
              }}
            />
            <div className="absolute -inset-2 bg-gradient-to-r from-[hsl(var(--gold-24k))] via-[hsl(var(--gold-pure))] to-[hsl(var(--gold-24k))] opacity-20 blur-xl rounded-full" />
          </>
        )}

        {/* Obsidian Depth Effect */}
        {variant === "obsidian" && isHovered && (
          <div 
            className="absolute inset-0 opacity-20"
            style={{
              background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, 
                hsl(var(--gold-24k) / 0.4) 0%, 
                hsl(var(--platinum) / 0.2) 50%, 
                transparent 80%)`
            }}
          />
        )}

        {/* Marble Veining */}
        {variant === "marble" && (
          <div className="absolute inset-0 opacity-10 pointer-events-none">
            <div className="absolute inset-0 bg-gradient-to-br from-transparent via-[hsl(var(--platinum))] to-transparent" />
          </div>
        )}

        {/* Divine Shimmer Animation */}
        {(variant === "divine" || variant === "liquid-24k") && (
          <div className="absolute inset-0 opacity-0 hover:opacity-100 transition-opacity duration-[var(--duration-luxurious)]">
            <div className="absolute inset-0 bg-gradient-to-r from-transparent via-[hsl(var(--gold-pure)/0.4)] to-transparent -skew-x-12 translate-x-[-200%] hover:translate-x-[200%] transition-transform duration-[var(--duration-luxurious)]" />
          </div>
        )}

        {/* Content Container */}
        <span className="relative z-20 flex items-center justify-center gap-3">
          {/* Loading Spinner */}
          {isLoading && (
            <div className="animate-spin rounded-full h-4 w-4 border-2 border-current border-t-transparent" />
          )}
          
          {/* Left Icon */}
          {!isLoading && icon && iconPosition === "left" && (
            <span className="transition-transform duration-300 group-hover:scale-110">
              {icon}
            </span>
          )}
          
          {/* Button Text */}
          <span className="relative">
            {children}
          </span>
          
          {/* Right Icon */}
          {!isLoading && icon && iconPosition === "right" && (
            <span className="transition-transform duration-300 group-hover:scale-110">
              {icon}
            </span>
          )}
        </span>

        {/* Ripple Effect on Click */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute inset-0 opacity-0 group-active:opacity-100 bg-gradient-radial from-white/20 via-transparent to-transparent transition-opacity duration-150" />
        </div>
      </button>
    )
  }
)

GoldenButton.displayName = "GoldenButton"

export { GoldenButton }