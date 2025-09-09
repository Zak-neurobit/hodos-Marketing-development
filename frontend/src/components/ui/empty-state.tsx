'use client'

import { LucideIcon } from 'lucide-react'
import { LuxuryCard } from './luxury-card'
import { GoldenButton } from './golden-button'

interface EmptyStateProps {
  icon?: LucideIcon
  title: string
  description: string
  action?: {
    label: string
    onClick: () => void
    variant?: 'luxury' | 'liquid' | 'glow'
    icon?: LucideIcon
  }
  className?: string
}

export function EmptyState({ 
  icon: Icon, 
  title, 
  description, 
  action, 
  className = "" 
}: EmptyStateProps) {
  return (
    <div className={`flex flex-col items-center justify-center p-12 text-center ${className}`}>
      {Icon && (
        <div className="w-16 h-16 mx-auto mb-6 text-gray-400 dark:text-gray-500">
          <Icon className="w-full h-full" />
        </div>
      )}
      
      <h3 className="text-xl font-semibold text-gray-900 dark:text-gray-100 mb-2">
        {title}
      </h3>
      
      <p className="text-gray-500 dark:text-gray-400 mb-8 max-w-md">
        {description}
      </p>
      
      {action && (
        <GoldenButton
          variant={action.variant || 'luxury'}
          onClick={action.onClick}
          icon={action.icon}
          iconPosition="left"
        >
          {action.label}
        </GoldenButton>
      )}
    </div>
  )
}

interface EmptyStateCardProps extends EmptyStateProps {
  variant?: 'default' | 'floating' | 'glass'
}

export function EmptyStateCard({ 
  variant = 'default', 
  ...props 
}: EmptyStateCardProps) {
  return (
    <LuxuryCard variant={variant} className="w-full">
      <EmptyState {...props} />
    </LuxuryCard>
  )
}