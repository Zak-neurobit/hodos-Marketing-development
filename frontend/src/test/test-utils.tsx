import React, { ReactElement } from 'react'
import { render, RenderOptions } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

// Add any providers here that your app needs
interface ProvidersProps {
  children: React.ReactNode
}

function AllTheProviders({ children }: ProvidersProps) {
  return (
    <>
      {/* Add any context providers, theme providers, etc. here */}
      {children}
    </>
  )
}

interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  // Add any custom options here
  initialRoute?: string
}

const customRender = (
  ui: ReactElement,
  options?: CustomRenderOptions
) => {
  const user = userEvent.setup()
  
  return {
    user,
    ...render(ui, { wrapper: AllTheProviders, ...options }),
  }
}

// re-export everything
export * from '@testing-library/react'

// override render method
export { customRender as render }