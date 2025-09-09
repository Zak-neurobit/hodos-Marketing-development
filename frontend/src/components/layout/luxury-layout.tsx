"use client"

import * as React from "react"
import { cn } from "@/lib/utils"

interface LuxuryLayoutProps {
  children: React.ReactNode
  variant?: "atelier" | "studio" | "couture" | "salon" | "divine"
  showParticles?: boolean
  showAmbientGlow?: boolean
  className?: string
}

export function LuxuryLayout({ 
  children, 
  variant = "atelier",
  showParticles = true,
  showAmbientGlow = true,
  className 
}: LuxuryLayoutProps) {
  const [mousePosition, setMousePosition] = React.useState({ x: 0, y: 0 })
  
  React.useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({
        x: (e.clientX / window.innerWidth) * 100,
        y: (e.clientY / window.innerHeight) * 100
      })
    }

    if (showAmbientGlow) {
      window.addEventListener('mousemove', handleMouseMove)
      return () => window.removeEventListener('mousemove', handleMouseMove)
    }
  }, [showAmbientGlow])

  const variantClasses = {
    atelier: "min-h-screen bg-gradient-to-br from-[hsl(var(--obsidian))] via-[hsl(var(--charcoal))] to-[hsl(var(--onyx))]",
    studio: "min-h-screen bg-gradient-to-br from-[hsl(var(--onyx))] via-[hsl(var(--midnight))] to-[hsl(var(--carbon))]",
    couture: "min-h-screen bg-gradient-to-br from-[hsl(var(--charcoal))] via-[hsl(var(--obsidian))] to-[hsl(var(--midnight))]",
    salon: "min-h-screen bg-[hsl(var(--obsidian))] relative",
    divine: "min-h-screen gradient-living-obsidian relative"
  }

  return (
    <div className={cn(variantClasses[variant], "relative overflow-hidden", className)}>
      {/* Ambient Background Elements */}
      {showAmbientGlow && (
        <>
          {/* Dynamic Ambient Glow Following Mouse */}
          <div 
            className="fixed inset-0 opacity-5 pointer-events-none transition-opacity duration-[var(--duration-slow)]"
            style={{
              background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, 
                hsl(var(--gold-24k) / 0.15) 0%, 
                hsl(var(--gold-pure) / 0.08) 20%, 
                transparent 60%)`
            }}
          />
          
          {/* Subtle Gold Veining */}
          <div className="fixed inset-0 opacity-10 pointer-events-none">
            <div className="absolute top-0 left-1/4 w-px h-full bg-gradient-to-b from-transparent via-[hsl(var(--gold-24k)/0.3)] to-transparent transform rotate-12" />
            <div className="absolute top-1/3 left-0 w-full h-px bg-gradient-to-r from-transparent via-[hsl(var(--gold-pure)/0.2)] to-transparent transform -rotate-2" />
            <div className="absolute bottom-1/4 right-1/3 w-px h-1/2 bg-gradient-to-b from-transparent via-[hsl(var(--champagne)/0.4)] to-transparent transform -rotate-8" />
            <div className="absolute top-2/3 right-1/4 w-1/3 h-px bg-gradient-to-r from-transparent via-[hsl(var(--gold-24k)/0.15)] to-transparent transform rotate-6" />
          </div>
        </>
      )}

      {/* Divine Particles */}
      {showParticles && (
        <div className="fixed inset-0 pointer-events-none z-10">
          <div className="absolute top-[15%] left-[10%] w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold-24k)/0.6)] to-transparent rounded-full animate-pulse" />
          <div className="absolute top-[25%] right-[15%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--gold-pure)/0.4)] to-transparent rounded-full animate-pulse delay-1000" />
          <div className="absolute top-[60%] left-[20%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--champagne)/0.5)] to-transparent rounded-full animate-pulse delay-2000" />
          <div className="absolute top-[80%] right-[25%] w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold-24k)/0.6)] to-transparent rounded-full animate-pulse delay-3000" />
          <div className="absolute top-[45%] right-[60%] w-0.5 h-0.5 bg-gradient-to-r from-[hsl(var(--platinum)/0.3)] to-transparent rounded-full animate-pulse delay-4000" />
          <div className="absolute top-[70%] left-[70%] w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold-pure)/0.5)] to-transparent rounded-full animate-pulse delay-5000" />
        </div>
      )}

      {/* Luxury Noise Texture */}
      <div 
        className="fixed inset-0 opacity-[0.008] pointer-events-none"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='luxuryNoise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='1.2' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23luxuryNoise)'/%3E%3C/svg%3E")`,
          backgroundSize: '80px 80px'
        }}
      />

      {/* Main Content Area */}
      <div className="relative z-20">
        {children}
      </div>

      {/* Subtle Border Glow for Divine Variant */}
      {variant === "divine" && (
        <div className="fixed inset-0 pointer-events-none">
          <div className="absolute inset-4 rounded-3xl border border-[hsl(var(--gold-24k)/0.1)] shadow-[inset_0_0_100px_hsl(var(--gold-24k)/0.03)]" />
        </div>
      )}
    </div>
  )
}

export type { LuxuryLayoutProps }