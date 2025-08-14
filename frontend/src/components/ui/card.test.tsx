import { describe, it, expect } from 'vitest'
import { render, screen } from '@/test/test-utils'
import { 
  Card, 
  CardHeader, 
  CardTitle, 
  CardDescription, 
  CardContent 
} from './card'

describe('Card Components', () => {
  describe('Card', () => {
    it('renders with default classes', () => {
      render(<Card data-testid="card">Card content</Card>)
      
      const card = screen.getByTestId('card')
      expect(card).toBeInTheDocument()
      expect(card).toHaveClass('rounded-lg', 'border', 'bg-card', 'shadow-sm')
    })

    it('accepts custom className', () => {
      render(<Card className="custom-card">Card content</Card>)
      
      const card = screen.getByText('Card content')
      expect(card).toHaveClass('custom-card')
    })
  })

  describe('CardHeader', () => {
    it('renders with spacing classes', () => {
      render(<CardHeader data-testid="header">Header content</CardHeader>)
      
      const header = screen.getByTestId('header')
      expect(header).toHaveClass('flex', 'flex-col', 'space-y-1.5', 'p-6')
    })
  })

  describe('CardTitle', () => {
    it('renders as h3 element', () => {
      render(<CardTitle>Card Title</CardTitle>)
      
      const title = screen.getByRole('heading', { level: 3 })
      expect(title).toBeInTheDocument()
      expect(title).toHaveTextContent('Card Title')
      expect(title).toHaveClass('text-2xl', 'font-semibold')
    })
  })

  describe('CardDescription', () => {
    it('renders with muted text', () => {
      render(<CardDescription>Card description text</CardDescription>)
      
      const description = screen.getByText('Card description text')
      expect(description).toBeInTheDocument()
      expect(description).toHaveClass('text-sm', 'text-muted-foreground')
    })
  })

  describe('CardContent', () => {
    it('renders with proper padding', () => {
      render(<CardContent data-testid="content">Content here</CardContent>)
      
      const content = screen.getByTestId('content')
      expect(content).toHaveClass('p-6', 'pt-0')
    })
  })

  describe('Complete Card', () => {
    it('renders a complete card with all components', () => {
      render(
        <Card>
          <CardHeader>
            <CardTitle>Dashboard Stats</CardTitle>
            <CardDescription>Your key metrics at a glance</CardDescription>
          </CardHeader>
          <CardContent>
            <p>Revenue: $10,000</p>
            <p>Users: 1,234</p>
          </CardContent>
        </Card>
      )

      expect(screen.getByRole('heading', { name: /dashboard stats/i })).toBeInTheDocument()
      expect(screen.getByText(/your key metrics at a glance/i)).toBeInTheDocument()
      expect(screen.getByText(/revenue: \$10,000/i)).toBeInTheDocument()
      expect(screen.getByText(/users: 1,234/i)).toBeInTheDocument()
    })
  })
})