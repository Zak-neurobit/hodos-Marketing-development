"use client"

import * as React from "react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { cn } from "@/lib/utils"

interface NavigationItem {
  href: string
  label: string
  icon?: React.ReactNode
  badge?: string | number
}

interface FloatingNavProps {
  items: NavigationItem[]
  className?: string
}

const FloatingNav: React.FC<FloatingNavProps> = ({ items, className }) => {
  const pathname = usePathname()
  const [mousePosition, setMousePosition] = React.useState({ x: 0, y: 0 })
  const [hoveredIndex, setHoveredIndex] = React.useState<number | null>(null)

  const handleMouseMove = React.useCallback((e: React.MouseEvent, index: number) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top
    setMousePosition({ x, y })
    setHoveredIndex(index)
  }, [])

  return (
    <nav className={cn(
      "fixed top-6 left-1/2 -translate-x-1/2 z-50",
      "surface-glass border-morph rounded-full px-2 py-2",
      "backdrop-blur-3xl border border-white/10",
      "shadow-[var(--shadow-luxury)]",
      className
    )}>
      <div className="flex items-center space-x-1">
        {items.map((item, index) => {
          const isActive = pathname === item.href
          const isHovered = hoveredIndex === index
          
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "relative group px-6 py-3 rounded-full transition-all",
                "duration-[var(--duration-slow)] ease-[var(--ease-magnetic)]",
                "text-sm font-medium tracking-wide",
                "focus:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--gold)/0.5)]",
                isActive 
                  ? "text-[hsl(var(--navy))] bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] shadow-[var(--glow-gold-subtle)]" 
                  : "text-[hsl(var(--foreground)/0.7)] hover:text-[hsl(var(--foreground))]"
              )}
              onMouseMove={(e) => handleMouseMove(e, index)}
              onMouseLeave={() => {
                setHoveredIndex(null)
                setMousePosition({ x: 0, y: 0 })
              }}
            >
              {/* Magnetic Hover Effect */}
              {isHovered && !isActive && (
                <div 
                  className="absolute inset-0 rounded-full opacity-20 transition-opacity duration-300"
                  style={{
                    background: `radial-gradient(circle at ${mousePosition.x}px ${mousePosition.y}px, 
                      hsl(var(--gold)/0.3) 0%, 
                      transparent 60%)`
                  }}
                />
              )}

              {/* Navigation Item Content */}
              <span className="relative z-10 flex items-center gap-2">
                {item.icon && (
                  <span className={cn(
                    "transition-transform duration-300",
                    isHovered && "scale-110 rotate-3"
                  )}>
                    {item.icon}
                  </span>
                )}
                
                <span className="relative">
                  {item.label}
                  
                  {/* Active Indicator */}
                  {isActive && (
                    <div className="absolute -bottom-1 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-[hsl(var(--navy))] to-transparent rounded-full" />
                  )}
                </span>

                {/* Badge */}
                {item.badge && (
                  <span className={cn(
                    "ml-1 px-2 py-0.5 text-xs font-bold rounded-full",
                    "bg-gradient-to-r from-red-500 to-red-600 text-white",
                    "animate-pulse shadow-[0_0_10px_rgba(239,68,68,0.5)]"
                  )}>
                    {item.badge}
                  </span>
                )}
              </span>

              {/* Orb Glow Effect on Active */}
              {isActive && (
                <>
                  <div className="absolute -inset-1 bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] rounded-full opacity-20 blur-md" />
                  <div className="absolute -inset-2 bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] rounded-full opacity-10 blur-xl animate-pulse" />
                </>
              )}
            </Link>
          )
        })}
      </div>

      {/* Ambient Particles */}
      <div className="absolute -top-2 -left-2 w-1 h-1 bg-gradient-to-r from-[hsl(var(--gold)/0.8)] to-transparent rounded-full animate-pulse" />
      <div className="absolute -bottom-2 -right-2 w-1 h-1 bg-gradient-to-r from-[hsl(var(--lapis-lazuli)/0.8)] to-transparent rounded-full animate-pulse delay-1000" />
    </nav>
  )
}

// Logo Component for Navigation
interface FloatingLogoProps {
  className?: string
  onClick?: () => void
}

const FloatingLogo: React.FC<FloatingLogoProps> = ({ className, onClick }) => {
  const [isHovered, setIsHovered] = React.useState(false)
  const router = useRouter()

  const handleClick = () => {
    if (onClick) {
      onClick()
    } else {
      router.push('/')
    }
  }

  return (
    <button
      onClick={handleClick}
      className={cn(
        "fixed top-6 left-6 z-50",
        "surface-glass border-morph rounded-full p-4",
        "backdrop-blur-3xl border border-white/10",
        "shadow-[var(--shadow-luxury)] transition-all duration-500",
        "magnetic-strong focus:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--gold)/0.5)]",
        isHovered && "shadow-[var(--glow-gold-medium)]",
        className
      )}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* HODOS Logo - Geometric H with Star */}
      <div className={cn(
        "relative w-8 h-8 transition-transform duration-500",
        isHovered && "scale-110 rotate-3"
      )}>
        {/* Geometric H */}
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="relative w-6 h-6">
            {/* Left vertical bar */}
            <div className="absolute left-0 top-0 w-1 h-6 bg-gradient-to-b from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--gold))] rounded-full" />
            {/* Right vertical bar */}
            <div className="absolute right-0 top-0 w-1 h-6 bg-gradient-to-b from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--gold))] rounded-full" />
            {/* Horizontal bar */}
            <div className="absolute left-0 top-1/2 -translate-y-1/2 w-6 h-1 bg-gradient-to-r from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--gold))] rounded-full" />
          </div>
        </div>
        
        {/* Star - Top right */}
        <div className={cn(
          "absolute -top-1 -right-1 w-2 h-2 transition-all duration-500",
          isHovered ? "scale-150 rotate-45" : "scale-100"
        )}>
          <div className="relative w-full h-full">
            <div className="absolute inset-0 bg-gradient-to-br from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] transform rotate-45" 
                 style={{
                   clipPath: 'polygon(50% 0%, 61% 35%, 98% 35%, 68% 57%, 79% 91%, 50% 70%, 21% 91%, 32% 57%, 2% 35%, 39% 35%)'
                 }}
            />
          </div>
        </div>

        {/* Breathing Glow */}
        {isHovered && (
          <div className="absolute inset-0 bg-gradient-to-br from-[hsl(var(--gold)/0.3)] to-[hsl(var(--lapis-lazuli)/0.3)] rounded-full animate-ping" />
        )}
      </div>
    </button>
  )
}

export { FloatingNav, FloatingLogo }