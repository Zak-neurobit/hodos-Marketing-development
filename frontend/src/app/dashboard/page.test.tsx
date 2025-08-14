import { describe, it, expect, vi, beforeEach, afterEach, Mock } from 'vitest'
import { render, screen, waitFor } from '@/test/test-utils'
import { useRouter } from 'next/navigation'
import DashboardPage from './page'

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: vi.fn(),
}))

// Mock fetch
global.fetch = vi.fn() as Mock

describe('DashboardPage Integration Tests', () => {
  const mockPush = vi.fn()
  const mockRouter = {
    push: mockPush,
  }

  beforeEach(() => {
    vi.clearAllMocks()
    ;(useRouter as unknown as Mock).mockReturnValue(mockRouter)
    
    // Mock localStorage
    const localStorageMock = {
      getItem: vi.fn(),
      setItem: vi.fn(),
      removeItem: vi.fn(),
      clear: vi.fn(),
    }
    Object.defineProperty(window, 'localStorage', {
      value: localStorageMock,
      writable: true,
    })
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  describe('Authentication', () => {
    it('redirects to login when no access token', () => {
      window.localStorage.getItem = vi.fn().mockReturnValue(null)
      
      render(<DashboardPage />)
      
      expect(mockPush).toHaveBeenCalledWith('/login')
    })

    it('does not redirect when access token exists', () => {
      window.localStorage.getItem = vi.fn().mockReturnValue('valid-token')
      ;(global.fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ name: 'John Doe', email: 'john@example.com' }),
      })
      
      render(<DashboardPage />)
      
      expect(mockPush).not.toHaveBeenCalled()
    })
  })

  describe('Data Loading', () => {
    beforeEach(() => {
      window.localStorage.getItem = vi.fn().mockReturnValue('valid-token')
    })

    it('shows loading state initially', () => {
      ;(global.fetch as Mock).mockImplementation(() => new Promise(() => {})) // Never resolves
      
      render(<DashboardPage />)
      
      expect(screen.getByText('Loading dashboard...')).toBeInTheDocument()
    })

    it('fetches and displays user data', async () => {
      const mockUser = { name: 'Jane Smith', email: 'jane@example.com' }
      ;(global.fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => mockUser,
      })
      
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Welcome back, Jane!')).toBeInTheDocument()
      })
    })

    it('handles fetch error gracefully', async () => {
      const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
      ;(global.fetch as Mock).mockRejectedValueOnce(new Error('Network error'))
      
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('Failed to fetch user data:', expect.any(Error))
      })
      
      consoleSpy.mockRestore()
    })
  })

  describe('Dashboard Content', () => {
    beforeEach(() => {
      window.localStorage.getItem = vi.fn().mockReturnValue('valid-token')
      ;(global.fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ name: 'Test User', email: 'test@example.com' }),
      })
    })

    it('displays all stat cards', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Total Spend')).toBeInTheDocument()
        expect(screen.getByText('$12,633.46')).toBeInTheDocument()
        expect(screen.getByText('Impressions')).toBeInTheDocument()
        expect(screen.getByText('495.3K')).toBeInTheDocument()
        expect(screen.getByText('Clicks')).toBeInTheDocument()
        expect(screen.getByText('12.9K')).toBeInTheDocument()
        expect(screen.getByText('Conversions')).toBeInTheDocument()
        expect(screen.getByText('896')).toBeInTheDocument()
      })
    })

    it('displays campaign table with mock data', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Summer Sale 2024')).toBeInTheDocument()
        expect(screen.getByText('Brand Awareness Campaign')).toBeInTheDocument()
        expect(screen.getByText('Holiday Product Launch')).toBeInTheDocument()
        expect(screen.getByText('Lead Generation Q4')).toBeInTheDocument()
      })
    })

    it('shows correct campaign statuses', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        const activeStatuses = screen.getAllByText('Active')
        expect(activeStatuses).toHaveLength(3)
        expect(screen.getByText('Paused')).toBeInTheDocument()
      })
    })

    it('displays quick action cards', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('AI Content Generator')).toBeInTheDocument()
        expect(screen.getByText('Analytics Dashboard')).toBeInTheDocument()
        expect(screen.getByText('Campaign Optimizer')).toBeInTheDocument()
      })
    })
  })

  describe('User Interactions', () => {
    beforeEach(() => {
      window.localStorage.getItem = vi.fn().mockReturnValue('valid-token')
      window.localStorage.removeItem = vi.fn()
      ;(global.fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ name: 'Test User', email: 'test@example.com' }),
      })
    })

    it('handles logout correctly', async () => {
      const { user } = render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Welcome back, Test!')).toBeInTheDocument()
      })
      
      const logoutButton = screen.getByRole('button', { name: 'Logout' })
      await user.click(logoutButton)
      
      expect(window.localStorage.removeItem).toHaveBeenCalledWith('access_token')
      expect(window.localStorage.removeItem).toHaveBeenCalledWith('refresh_token')
      expect(mockPush).toHaveBeenCalledWith('/login')
    })

    it('renders user initial in avatar', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('T')).toBeInTheDocument() // First letter of "Test User"
      })
    })
  })

  describe('Navigation Links', () => {
    beforeEach(() => {
      window.localStorage.getItem = vi.fn().mockReturnValue('valid-token')
      ;(global.fetch as Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ name: 'Test User', email: 'test@example.com' }),
      })
    })

    it('contains all navigation links', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('link', { name: 'Dashboard' })).toHaveAttribute('href', '/dashboard')
        expect(screen.getByRole('link', { name: 'Campaigns' })).toHaveAttribute('href', '/campaigns')
        expect(screen.getByRole('link', { name: 'Analytics' })).toHaveAttribute('href', '/analytics')
        expect(screen.getByRole('link', { name: 'AI Tools' })).toHaveAttribute('href', '/ai-tools')
      })
    })

    it('links to campaign details', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        const viewLinks = screen.getAllByText('View')
        expect(viewLinks[0].closest('a')).toHaveAttribute('href', '/campaigns/1')
      })
    })
  })
})