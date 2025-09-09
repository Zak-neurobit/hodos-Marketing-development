'use client'

import { Moon, Sun } from 'lucide-react'
import { useTheme } from './theme-provider'

export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()

  return (
    <button
      onClick={toggleTheme}
      className="relative p-2 rounded-lg bg-background border border-border hover:bg-secondary/50 transition-colors"
      aria-label="Toggle theme"
    >
      <div className="relative w-5 h-5">
        <Sun 
          className={`absolute w-5 h-5 transition-all duration-300 ${
            theme === 'light' 
              ? 'rotate-0 scale-100 text-foreground' 
              : 'rotate-90 scale-0 text-muted-foreground'
          }`} 
        />
        <Moon 
          className={`absolute w-5 h-5 transition-all duration-300 ${
            theme === 'dark' 
              ? 'rotate-0 scale-100 text-foreground' 
              : '-rotate-90 scale-0 text-muted-foreground'
          }`} 
        />
      </div>
    </button>
  )
}