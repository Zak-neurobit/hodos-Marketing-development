import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "@/lib/utils"
import { Loader2 } from "lucide-react"

const buttonVariants = cva(
  "relative inline-flex items-center justify-center whitespace-nowrap font-medium ring-offset-background transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lapis-500 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 overflow-hidden group active:scale-95",
  {
    variants: {
      variant: {
        // Primary HODOS Lapis Lazuli variant
        primary: "bg-lapis-500 text-white hover:bg-lapis-600 active:bg-lapis-700 shadow-md hover:shadow-lg hover:shadow-lapis-500/25 font-semibold",
        
        // Secondary HODOS Gold variant  
        secondary: "bg-gold-500 text-white hover:bg-gold-600 active:bg-gold-700 shadow-md hover:shadow-lg hover:shadow-gold-500/25 font-semibold",
        
        // Luxury variants
        luxury: "bg-gradient-to-r from-lapis-500 to-lapis-600 text-white hover:from-lapis-600 hover:to-lapis-700 shadow-lg hover:shadow-xl hover:shadow-lapis-500/30 font-semibold transform hover:-translate-y-0.5 transition-all duration-300",
        
        gold: "bg-gradient-to-r from-gold-500 to-gold-600 text-white hover:from-gold-600 hover:to-gold-700 shadow-lg hover:shadow-xl hover:shadow-gold-500/30 font-semibold transform hover:-translate-y-0.5 transition-all duration-300",
        
        // Outline variants
        outline: "border-2 border-lapis-500 text-lapis-500 bg-transparent hover:bg-lapis-50 dark:hover:bg-lapis-950/10 font-semibold",
        
        "outline-gold": "border-2 border-gold-500 text-gold-600 bg-transparent hover:bg-gold-50 dark:hover:bg-gold-950/10 font-semibold",
        
        // Ghost variants
        ghost: "text-lapis-500 hover:bg-lapis-50 dark:hover:bg-lapis-950/10 font-medium",
        
        "ghost-gold": "text-gold-600 hover:bg-gold-50 dark:hover:bg-gold-950/10 font-medium",
        
        // Destructive
        destructive: "bg-error-500 text-white hover:bg-error-600 active:bg-error-700 shadow-md hover:shadow-lg hover:shadow-error-500/25 font-semibold",
        
        // Link
        link: "text-lapis-500 underline-offset-4 hover:underline hover:text-lapis-600 font-medium p-0 h-auto",
        
        // Glass morphism
        glass: "bg-white/10 backdrop-blur-md border border-white/20 text-white hover:bg-white/20 shadow-lg hover:shadow-xl font-medium",
        
        // Success variants
        success: "bg-success-500 text-white hover:bg-success-600 active:bg-success-700 shadow-md hover:shadow-lg hover:shadow-success-500/25 font-semibold",
      },
      size: {
        sm: "h-9 px-3 text-sm rounded-md",
        default: "h-10 px-4 py-2 text-sm rounded-md",
        lg: "h-11 px-6 text-base rounded-lg",
        xl: "h-12 px-8 text-lg rounded-lg",
        "2xl": "h-14 px-10 text-xl rounded-xl",
        icon: "h-10 w-10 p-0 rounded-md",
        "icon-sm": "h-8 w-8 p-0 rounded-md",
        "icon-lg": "h-12 w-12 p-0 rounded-lg",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "default",
    },
  }
)

// Ripple effect hook
const useRipple = () => {
  const [ripples, setRipples] = React.useState<Array<{ x: number; y: number; id: number }>>([])

  const createRipple = React.useCallback((event: React.MouseEvent<HTMLButtonElement>) => {
    const button = event.currentTarget
    const rect = button.getBoundingClientRect()
    const x = event.clientX - rect.left
    const y = event.clientY - rect.top
    const id = Date.now()

    setRipples(prev => [...prev, { x, y, id }])

    // Remove ripple after animation
    setTimeout(() => {
      setRipples(prev => prev.filter(ripple => ripple.id !== id))
    }, 600)
  }, [])

  return { ripples, createRipple }
}

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  loading?: boolean
  leftIcon?: React.ReactNode
  rightIcon?: React.ReactNode
  ripple?: boolean
  fullWidth?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ 
    className, 
    variant, 
    size, 
    loading = false, 
    leftIcon, 
    rightIcon, 
    ripple = true,
    fullWidth = false,
    children, 
    onClick,
    disabled,
    ...props 
  }, ref) => {
    const { ripples, createRipple } = useRipple()

    const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
      if (ripple && !disabled && !loading) {
        createRipple(event)
      }
      if (onClick && !disabled && !loading) {
        onClick(event)
      }
    }

    const isDisabled = disabled || loading

    return (
      <button
        className={cn(
          buttonVariants({ variant, size }),
          fullWidth && "w-full",
          className
        )}
        ref={ref}
        onClick={handleClick}
        disabled={isDisabled}
        {...props}
      >
        {/* Ripple effects */}
        {ripple && ripples.map(ripple => (
          <span
            key={ripple.id}
            className="absolute bg-white/30 rounded-full pointer-events-none animate-ripple"
            style={{
              left: ripple.x - 10,
              top: ripple.y - 10,
              width: 20,
              height: 20,
            }}
          />
        ))}

        {/* Loading spinner */}
        {loading && (
          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
        )}

        {/* Left icon */}
        {!loading && leftIcon && (
          <span className="mr-2 flex items-center">
            {leftIcon}
          </span>
        )}

        {/* Button content */}
        <span className="flex items-center">
          {children}
        </span>

        {/* Right icon */}
        {!loading && rightIcon && (
          <span className="ml-2 flex items-center">
            {rightIcon}
          </span>
        )}

        {/* Hover effect for luxury variants */}
        {(variant === 'luxury' || variant === 'gold') && (
          <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent -skew-x-12 transform -translate-x-full group-hover:translate-x-full transition-transform duration-1000 ease-out" />
        )}
      </button>
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }