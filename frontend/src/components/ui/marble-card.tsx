"use client"

import * as React from "react"
import { cn } from "@/lib/utils"

interface MarbleCardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "obsidian" | "onyx" | "charcoal" | "midnight"
  veining?: "gold" | "platinum" | "subtle" | "none"
  glow?: boolean
  shimmer?: boolean
  children: React.ReactNode
}

const MarbleCard = React.forwardRef<HTMLDivElement, MarbleCardProps>(
  ({ 
    className, 
    variant = "obsidian", 
    veining = "gold",
    glow = false,
    shimmer = false,
    children, 
    ...props 
  }, ref) => {
    const [mousePosition, setMousePosition] = React.useState({ x: 0, y: 0 })
    const [isHovered, setIsHovered] = React.useState(false)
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

      const handleMouseEnter = () => setIsHovered(true)
      const handleMouseLeave = () => setIsHovered(false)

      card.addEventListener('mousemove', handleMouseMove)
      card.addEventListener('mouseenter', handleMouseEnter)
      card.addEventListener('mouseleave', handleMouseLeave)
      
      return () => {
        card.removeEventListener('mousemove', handleMouseMove)
        card.removeEventListener('mouseenter', handleMouseEnter)
        card.removeEventListener('mouseleave', handleMouseLeave)
      }
    }, [])

    const baseClasses = `
      relative overflow-hidden
      transition-all duration-[var(--duration-slow)] ease-[var(--ease-silk)]
      transform-gpu
      rounded-[var(--radius)]
    `

    const variantClasses = {
      obsidian: "bg-gradient-to-br from-[hsl(var(--obsidian))] via-[hsl(var(--charcoal))] to-[hsl(var(--onyx))] border border-[hsl(var(--carbon))]",
      onyx: "bg-gradient-to-br from-[hsl(var(--onyx))] via-[hsl(var(--midnight))] to-[hsl(var(--carbon))] border border-[hsl(var(--silver)/0.1)]",
      charcoal: "bg-gradient-to-br from-[hsl(var(--charcoal))] via-[hsl(var(--onyx))] to-[hsl(var(--midnight))] border border-[hsl(var(--platinum)/0.1)]",
      midnight: "bg-gradient-to-br from-[hsl(var(--midnight))] via-[hsl(var(--carbon))] to-[hsl(var(--charcoal))] border border-[hsl(var(--gold-24k)/0.1)]"
    }

    const veiningElements = {
      gold: (
        <>
          <div className="absolute top-0 left-1/4 w-px h-full bg-gradient-to-b from-transparent via-[hsl(var(--gold-24k)/0.3)] to-transparent transform rotate-12 opacity-60" />
          <div className="absolute top-1/3 left-0 w-full h-px bg-gradient-to-r from-transparent via-[hsl(var(--gold-pure)/0.4)] to-transparent transform -rotate-3 opacity-70" />
          <div className="absolute bottom-1/4 right-1/3 w-px h-1/2 bg-gradient-to-b from-transparent via-[hsl(var(--gold-24k)/0.3)] to-transparent transform -rotate-6 opacity-50" />
          <div className="absolute top-2/3 right-1/4 w-1/3 h-px bg-gradient-to-r from-transparent via-[hsl(var(--champagne)/0.2)] to-transparent transform rotate-12 opacity-40" />
        </>
      ),
      platinum: (
        <>
          <div className="absolute top-0 left-1/3 w-px h-full bg-gradient-to-b from-transparent via-[hsl(var(--platinum)/0.4)] to-transparent transform rotate-8 opacity-50" />
          <div className="absolute top-1/4 left-0 w-full h-px bg-gradient-to-r from-transparent via-[hsl(var(--silver)/0.3)] to-transparent transform -rotate-2 opacity-60" />
          <div className="absolute bottom-1/3 right-1/4 w-px h-1/3 bg-gradient-to-b from-transparent via-[hsl(var(--platinum)/0.3)] to-transparent transform -rotate-12 opacity-40" />
        </>
      ),
      subtle: (
        <>
          <div className="absolute top-0 left-1/2 w-px h-full bg-gradient-to-b from-transparent via-[hsl(var(--silver)/0.2)] to-transparent transform rotate-3 opacity-30" />
          <div className="absolute top-1/2 left-0 w-full h-px bg-gradient-to-r from-transparent via-[hsl(var(--platinum)/0.15)] to-transparent opacity-25" />
        </>
      ),
      none: null
    }

    return (
      <div
        ref={ref}
        className={cn(
          baseClasses,
          variantClasses[variant],
          glow && isHovered && "shadow-[var(--shadow-obsidian-medium)]",
          shimmer && "marble-shimmer",
          "hover:shadow-[var(--shadow-obsidian-soft)]",
          className
        )}
        style={{
          '--mouse-x': `${mousePosition.x}%`,
          '--mouse-y': `${mousePosition.y}%`
        } as React.CSSProperties}
        {...props}
      >
        {/* Marble Veining */}
        {veining !== "none" && (
          <div className="absolute inset-0 pointer-events-none">
            {veiningElements[veining]}
          </div>
        )}

        {/* Interactive Glow Following Mouse */}
        {glow && (
          <div 
            className={cn(
              "absolute inset-0 opacity-0 transition-opacity duration-[var(--duration-normal)] pointer-events-none",
              isHovered && "opacity-100"
            )}
            style={{
              background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, 
                ${variant === 'midnight' ? 'hsl(var(--gold-24k) / 0.1)' : 'hsl(var(--platinum) / 0.05)'} 0%, 
                transparent 60%)`
            }}
          />
        )}

        {/* Divine Particles for Enhanced Luxury */}
        {variant === "obsidian" && (
          <>
            <div className="absolute top-[10%] left-[8%] w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold-24k)/0.6)] to-transparent rounded-full animate-pulse" />
            <div className="absolute top-[75%] right-[12%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--gold-pure)/0.4)] to-transparent rounded-full animate-pulse delay-1000" />
            <div className="absolute top-[40%] left-[85%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--champagne)/0.5)] to-transparent rounded-full animate-pulse delay-2000" />
          </>
        )}

        {/* Content with Luxury Spacing */}
        <div className="relative z-10 p-[var(--space-lg)]">
          {children}
        </div>

        {/* Subtle Border Glow */}
        <div className="absolute inset-0 rounded-[var(--radius)] border border-transparent bg-gradient-to-br from-[hsl(var(--gold-24k)/0.1)] via-transparent to-[hsl(var(--platinum)/0.05)] opacity-0 hover:opacity-100 transition-opacity duration-[var(--duration-slow)] pointer-events-none" />
      </div>
    )
  }
)

MarbleCard.displayName = "MarbleCard"

export { MarbleCard }
export type { MarbleCardProps }