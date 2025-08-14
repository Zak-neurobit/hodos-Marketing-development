import { test, expect } from '@playwright/test'

test.describe('Authentication Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Start from the home page
    await page.goto('/')
  })

  test('user can navigate to login page', async ({ page }) => {
    // Click the login link
    await page.click('text=Login')

    // Verify we're on the login page
    await expect(page).toHaveURL('/login')
    await expect(page.locator('h1')).toContainText('Welcome Back')
  })

  test('user can login with valid credentials', async ({ page }) => {
    // Navigate to login
    await page.goto('/login')

    // Fill in the form
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')

    // Mock the API response
    await page.route('**/api/v1/auth/login', async route => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          access_token: 'fake-jwt-token',
          refresh_token: 'fake-refresh-token',
          token_type: 'bearer'
        })
      })
    })

    // Mock the user endpoint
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

    // Submit the form
    await page.click('button[type="submit"]')

    // Verify redirect to dashboard
    await expect(page).toHaveURL('/dashboard')
    await expect(page.locator('text=Welcome back, Test!')).toBeVisible()
  })

  test('shows error on invalid credentials', async ({ page }) => {
    await page.goto('/login')

    // Fill in the form
    await page.fill('input[type="email"]', 'wrong@example.com')
    await page.fill('input[type="password"]', 'wrongpassword')

    // Mock the API response for failed login
    await page.route('**/api/v1/auth/login', async route => {
      await route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Invalid credentials'
        })
      })
    })

    // Submit the form
    await page.click('button[type="submit"]')

    // Verify error message is shown
    await expect(page.locator('text=Invalid email or password')).toBeVisible()
  })

  test('user can logout', async ({ page, context }) => {
    // Set authentication token
    await context.addCookies([{
      name: 'access_token',
      value: 'fake-jwt-token',
      domain: 'localhost',
      path: '/'
    }])

    // Mock the user endpoint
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

    // Go to dashboard
    await page.goto('/dashboard')

    // Find and click the logout button
    const logoutButton = page.locator('button').filter({ hasText: '' }).last()
    await logoutButton.click()

    // Verify redirect to login
    await expect(page).toHaveURL('/login')
  })

  test('protected routes redirect to login when not authenticated', async ({ page }) => {
    // Try to access dashboard without authentication
    await page.goto('/dashboard')

    // Should redirect to login
    await expect(page).toHaveURL('/login')
  })
})