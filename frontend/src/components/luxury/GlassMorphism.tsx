'use client'

import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'

interface GlassMorphismProps {
  children: React.ReactNode
  className?: string
  variant?: 'light' | 'dark' | 'gold'
  blur?: 'sm' | 'md' | 'lg' | 'xl'
  animate?: boolean
}

export default function GlassMorphism({
  children,
  className,
  variant = 'dark',
  blur = 'md',
  animate = true
}: GlassMorphismProps) {
  const blurSizes = {
    sm: 'backdrop-blur-sm',
    md: 'backdrop-blur-md',
    lg: 'backdrop-blur-lg',
    xl: 'backdrop-blur-xl'
  }
  
  const variants = {
    light: 'bg-white/10 border-white/20',
    dark: 'bg-black/30 border-white/10',
    gold: 'bg-gradient-to-br from-gold-400/10 to-gold-600/10 border-gold-400/20'
  }
  
  return (
    <motion.div
      initial={animate ? { opacity: 0, y: 20 } : {}}
      animate={animate ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.6 }}
      className={cn(
        'relative rounded-2xl border',
        blurSizes[blur],
        variants[variant],
        'shadow-2xl',
        className
      )}
    >
      {/* Sheen effect */}
      <div className="absolute inset-0 rounded-2xl bg-gradient-to-tr from-white/0 via-white/5 to-white/0 pointer-events-none" />
      
      {/* Content */}
      <div className="relative z-10">
        {children}
      </div>
    </motion.div>
  )
}