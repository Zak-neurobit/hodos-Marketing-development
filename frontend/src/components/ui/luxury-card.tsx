"use client"

import * as React from "react"
import { cn } from "@/lib/utils"

interface LuxuryCardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "obsidian" | "marble" | "floating-luxury" | "glass" | "divine"
  glow?: "gold" | "platinum" | "divine" | "none"
  shimmer?: boolean
  breathing?: "divine" | "subtle" | "none"
  particles?: boolean
  children: React.ReactNode
}

const LuxuryCard = React.forwardRef<HTMLDivElement, LuxuryCardProps>(
  ({ className, variant = "obsidian", glow = "none", shimmer = false, breathing = "none", particles = false, children, ...props }, ref) => {
    const [mousePosition, setMousePosition] = React.useState({ x: 0, y: 0 })
    const cardRef = React.useRef<HTMLDivElement>(null)

    React.useEffect(() => {
      const card = cardRef.current
      if (!card) return

      const handleMouseMove = (e: MouseEvent) => {
        const rect = card.getBoundingClientRect()
        const x = ((e.clientX - rect.left) / rect.width) * 100
        const y = ((e.clientY - rect.top) / rect.height) * 100
        setMousePosition({ x, y })
      }

      card.addEventListener('mousemove', handleMouseMove)
      return () => card.removeEventListener('mousemove', handleMouseMove)
    }, [])

    const baseClasses = "relative overflow-hidden transition-all duration-[var(--duration-slow)] ease-[var(--ease-silk)]"
    
    const variantClasses = {
      obsidian: "surface-obsidian",
      marble: "surface-marble marble-shimmer",
      "floating-luxury": "surface-floating-luxury",
      glass: "surface-glass",
      divine: "surface-obsidian breathing-divine"
    }

    const glowClasses = {
      gold: "hover:shadow-[var(--glow-gold-medium)]",
      platinum: "hover:shadow-[var(--glow-platinum)]", 
      divine: "glow-divine",
      none: ""
    }

    const breathingClasses = {
      divine: "breathing-divine",
      subtle: "pulse-divine",
      none: ""
    }

    return (
      <div
        ref={ref}
        className={cn(
          baseClasses,
          variantClasses[variant],
          glowClasses[glow],
          breathingClasses[breathing],
          shimmer && "gold-shimmer",
          className
        )}
        style={{
          '--mouse-x': `${mousePosition.x}%`,
          '--mouse-y': `${mousePosition.y}%`
        } as React.CSSProperties}
        {...props}
      >
        {/* Divine Gold Aura Following Mouse */}
        {variant === "floating-luxury" && (
          <div 
            className="absolute inset-0 opacity-0 hover:opacity-100 transition-opacity duration-[var(--duration-luxurious)] pointer-events-none"
            style={{
              background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, hsl(var(--gold-24k) / 0.15) 0%, hsl(var(--gold-pure) / 0.05) 30%, transparent 60%)`
            }}
          />
        )}

        {/* Obsidian Depth Effect */}
        {variant === "obsidian" && (
          <div 
            className="absolute inset-0 opacity-0 hover:opacity-30 transition-opacity duration-[var(--duration-normal)] pointer-events-none"
            style={{
              background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, hsl(var(--gold-24k) / 0.1) 0%, transparent 70%)`
            }}
          />
        )}
        
        {/* Content Container with Luxury Padding */}
        <div className="relative z-10 p-[var(--space-md)]">
          {children}
        </div>

        {/* Divine Particles */}
        {particles && (
          <>
            <div className="absolute top-[15%] left-[10%] w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold-24k))] to-transparent rounded-full animate-pulse opacity-60" />
            <div className="absolute top-[25%] right-[15%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--gold-pure))] to-transparent rounded-full animate-pulse delay-1000 opacity-40" />
            <div className="absolute top-[60%] left-[20%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--champagne))] to-transparent rounded-full animate-pulse delay-2000 opacity-50" />
            <div className="absolute top-[80%] right-[25%] w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold-24k))] to-transparent rounded-full animate-pulse delay-3000 opacity-60" />
          </>
        )}

        {/* Marble Veining Effect */}
        {variant === "marble" && (
          <div className="absolute inset-0 opacity-20 pointer-events-none">
            <div className="absolute top-0 left-1/4 w-px h-full bg-gradient-to-b from-transparent via-[hsl(var(--platinum))] to-transparent transform rotate-12 opacity-30" />
            <div className="absolute top-1/3 left-0 w-full h-px bg-gradient-to-r from-transparent via-[hsl(var(--gold-24k) / 0.3)] to-transparent transform -rotate-3 opacity-40" />
            <div className="absolute bottom-1/4 right-1/3 w-px h-1/2 bg-gradient-to-b from-transparent via-[hsl(var(--platinum))] to-transparent transform -rotate-6 opacity-25" />
          </div>
        )}
      </div>
    )
  }
)

LuxuryCard.displayName = "LuxuryCard"

export { LuxuryCard }