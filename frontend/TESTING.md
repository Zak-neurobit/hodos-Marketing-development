# HODOS Marketing Frontend Testing Guide

## Overview

This project uses a modern testing stack for 2025:
- **Vitest** - Fast unit and integration testing
- **React Testing Library** - Component testing with user-centric approach
- **Playwright** - End-to-end testing across browsers

## Quick Start

### Install dependencies
```bash
npm install
# or
bun install
```

### Install Playwright browsers (first time only)
```bash
npm run e2e:install
# or
bun run e2e:install
```

## Running Tests

### Unit & Integration Tests

```bash
# Run all tests
npm test

# Run tests in watch mode (development)
npm run test:watch

# Run tests with coverage
npm run test:coverage

# Open Vitest UI
npm run test:ui

# Run tests in CI mode
npm run test:ci
```

### E2E Tests

```bash
# Run all E2E tests
npm run e2e

# Open Playwright UI
npm run e2e:ui

# Debug E2E tests
npm run e2e:debug

# View E2E test report
npm run e2e:report
```

### Run All Tests

```bash
npm run test:all
```

## Test Structure

```
frontend/
├── src/
│   ├── components/
│   │   └── ui/
│   │       ├── button.tsx
│   │       └── button.test.tsx      # Component unit test
│   ├── app/
│   │   └── dashboard/
│   │       ├── page.tsx
│   │       └── page.test.tsx        # Integration test
│   ├── lib/
│   │   ├── utils.ts
│   │   └── utils.test.ts            # Utility function tests
│   └── test/
│       ├── setup.ts                 # Vitest setup
│       ├── test-utils.tsx           # Custom render utilities
│       └── mocks/                   # Mock data and handlers
├── e2e/
│   ├── auth.spec.ts                 # Authentication E2E tests
│   └── dashboard.spec.ts            # Dashboard E2E tests
├── vitest.config.ts                 # Vitest configuration
└── playwright.config.ts             # Playwright configuration
```

## Writing Tests

### Unit Tests

```tsx
import { describe, it, expect } from 'vitest'
import { render, screen } from '@/test/test-utils'
import { Button } from './button'

describe('Button', () => {
  it('renders with text', () => {
    render(<Button>Click me</Button>)
    expect(screen.getByRole('button', { name: /click me/i })).toBeInTheDocument()
  })
})
```

### Integration Tests

```tsx
import { describe, it, expect, vi } from 'vitest'
import { render, screen, waitFor } from '@/test/test-utils'
import DashboardPage from './page'

describe('Dashboard Integration', () => {
  it('loads and displays data', async () => {
    render(<DashboardPage />)
    
    await waitFor(() => {
      expect(screen.getByText('Welcome back')).toBeInTheDocument()
    })
  })
})
```

### E2E Tests

```ts
import { test, expect } from '@playwright/test'

test('user can login', async ({ page }) => {
  await page.goto('/login')
  await page.fill('input[type="email"]', 'test@example.com')
  await page.fill('input[type="password"]', 'password')
  await page.click('button[type="submit"]')
  
  await expect(page).toHaveURL('/dashboard')
})
```

## Test Utilities

### Custom Render

The `test-utils.tsx` file provides a custom render function that:
- Wraps components with necessary providers
- Returns a pre-configured `user` object for simulating interactions
- Re-exports all React Testing Library utilities

```tsx
import { render } from '@/test/test-utils'

const { user } = render(<MyComponent />)
await user.click(screen.getByRole('button'))
```

### Mocking

#### API Mocking
```ts
import { apiClient, mockApiResponses } from '@/test/mocks/api-client'

// Mock a specific response
apiClient.get.mockResolvedValueOnce({ data: mockApiResponses.campaigns.list() })
```

#### Next.js Navigation
Navigation hooks are automatically mocked in the test setup.

## Coverage Reports

After running tests with coverage:

```bash
npm run test:coverage
```

Coverage reports are generated in:
- Terminal output
- `coverage/` directory (HTML report)
- `coverage/coverage-final.json` (for CI tools)

## CI/CD Integration

The test suite is designed to run in CI environments:

```yaml
# Example GitHub Actions
- name: Run tests
  run: |
    npm ci
    npm run test:ci
    npm run e2e:install
    npm run e2e
```

## Best Practices

1. **Write tests that resemble how users interact with your app**
   - Query by role, label, or text rather than test IDs
   - Test behavior, not implementation details

2. **Use the right test type**
   - Unit tests: Pure functions, utilities, isolated components
   - Integration tests: Component interactions, API integration
   - E2E tests: Critical user flows, cross-browser compatibility

3. **Keep tests maintainable**
   - Use descriptive test names
   - Extract common setup into utilities
   - Avoid testing implementation details

4. **Mock external dependencies**
   - API calls
   - Browser APIs
   - Third-party libraries

5. **Run tests frequently**
   - Use watch mode during development
   - Run full suite before committing
   - Let CI catch edge cases

## Troubleshooting

### Tests failing locally but not in CI
- Check for timezone differences
- Ensure all dependencies are installed
- Clear test caches: `rm -rf node_modules/.cache`

### Playwright browser issues
- Re-install browsers: `npm run e2e:install`
- Check system requirements for each browser

### Coverage not generating
- Ensure `@vitest/coverage-v8` is installed
- Check `vitest.config.ts` coverage settings
- Run with `--coverage` flag

## Resources

- [Vitest Documentation](https://vitest.dev/)
- [React Testing Library](https://testing-library.com/react)
- [Playwright Documentation](https://playwright.dev/)
- [Testing Best Practices](https://kentcdodds.com/blog/common-mistakes-with-react-testing-library)