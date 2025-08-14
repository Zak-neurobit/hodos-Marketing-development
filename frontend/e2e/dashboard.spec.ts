import { test, expect } from '@playwright/test'

test.describe('Dashboard Functionality', () => {
  test.beforeEach(async ({ page, context }) => {
    // Mock authentication
    await context.addInitScript(() => {
      window.localStorage.setItem('access_token', 'fake-jwt-token')
      window.localStorage.setItem('refresh_token', 'fake-refresh-token')
    })

    // Mock API endpoints
    await page.route('**/api/v1/auth/me', async route => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: '1',
          name: 'Test User',
          email: 'test@example.com'
        })
      })
    })

    // Navigate to dashboard
    await page.goto('/dashboard')
  })

  test('displays user information correctly', async ({ page }) => {
    await expect(page.locator('text=Welcome back, Test!')).toBeVisible()
    await expect(page.locator('text=Test User')).toBeVisible()
  })

  test('shows all main stats cards', async ({ page }) => {
    const statsLabels = ['Total Spend', 'Impressions', 'Clicks', 'Conversions']
    
    for (const label of statsLabels) {
      await expect(page.locator(`text=${label}`)).toBeVisible()
    }

    // Check specific values
    await expect(page.locator('text=$12,633.46')).toBeVisible()
    await expect(page.locator('text=495.3K')).toBeVisible()
    await expect(page.locator('text=12.9K')).toBeVisible()
    await expect(page.locator('text=896')).toBeVisible()
  })

  test('displays campaign table with data', async ({ page }) => {
    // Check table headers
    await expect(page.locator('th:has-text("Campaign")')).toBeVisible()
    await expect(page.locator('th:has-text("Status")')).toBeVisible()
    await expect(page.locator('th:has-text("Budget")')).toBeVisible()
    await expect(page.locator('th:has-text("Performance")')).toBeVisible()

    // Check campaign data
    await expect(page.locator('text=Summer Sale 2024')).toBeVisible()
    await expect(page.locator('text=Brand Awareness Campaign')).toBeVisible()
    await expect(page.locator('text=Holiday Product Launch')).toBeVisible()
    await expect(page.locator('text=Lead Generation Q4')).toBeVisible()
  })

  test('can navigate to different sections', async ({ page }) => {
    // Test navigation links
    await page.click('text=Campaigns')
    await expect(page).toHaveURL('/campaigns')

    await page.click('text=Analytics')
    await expect(page).toHaveURL('/analytics')

    await page.click('text=AI Tools')
    await expect(page).toHaveURL('/ai-tools')
  })

  test('quick action cards are clickable', async ({ page }) => {
    // Test AI Content Generator
    await page.click('text=AI Content Generator')
    await expect(page).toHaveURL('/ai-tools/content')

    await page.goto('/dashboard')

    // Test Analytics Dashboard
    await page.click('h3:has-text("Analytics Dashboard")')
    await expect(page).toHaveURL('/analytics')

    await page.goto('/dashboard')

    // Test Campaign Optimizer
    await page.click('text=Campaign Optimizer')
    await expect(page).toHaveURL('/campaigns/optimize')
  })

  test('campaign progress bars display correctly', async ({ page }) => {
    // Check that progress bars are visible
    const progressBars = page.locator('.bg-blue-600')
    await expect(progressBars.first()).toBeVisible()
    
    // Verify at least one progress bar exists for each campaign
    const count = await progressBars.count()
    expect(count).toBeGreaterThanOrEqual(4) // 4 campaigns
  })

  test('new campaign button is present and clickable', async ({ page }) => {
    const newCampaignButton = page.locator('text=New Campaign')
    await expect(newCampaignButton).toBeVisible()
    
    await newCampaignButton.click()
    await expect(page).toHaveURL('/campaigns/new')
  })

  test('responsive design works on mobile', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 })

    // Check that key elements are still visible
    await expect(page.locator('text=Welcome back, Test!')).toBeVisible()
    await expect(page.locator('text=Total Spend')).toBeVisible()
    await expect(page.locator('text=Active Campaigns')).toBeVisible()
  })

  test('performance metrics calculate correctly', async ({ page }) => {
    // Check conversion rate calculation
    // Summer Sale: 248 conversions / 3892 clicks = 6.4% CVR
    await expect(page.locator('text=6.4% CVR').first()).toBeVisible()
  })
})