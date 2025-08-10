'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export default function Home() {
  const [isLoading, setIsLoading] = useState(false)

  const handleGetStarted = () => {
    setIsLoading(true)
    // TODO: Implement navigation to dashboard
    setTimeout(() => setIsLoading(false), 1000)
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="z-10 max-w-5xl w-full items-center justify-between font-mono text-sm">
        <h1 className="text-4xl font-bold text-center mb-8">
          HODOS Marketing
        </h1>
        <p className="text-xl text-center mb-12 text-gray-600">
          AI-Powered Marketing Automation Platform
        </p>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
          <Card>
            <CardHeader>
              <CardTitle>AI Content Generation</CardTitle>
              <CardDescription>
                Generate ad copy, images, and videos with AI
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Create compelling marketing content in seconds using advanced AI models.
              </p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle>Multi-Platform Campaigns</CardTitle>
              <CardDescription>
                Manage campaigns across all major platforms
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Facebook, Google, TikTok, LinkedIn - all in one place.
              </p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle>Smart Optimization</CardTitle>
              <CardDescription>
                AI-powered campaign optimization
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Automatically optimize budgets and targeting for maximum ROI.
              </p>
            </CardContent>
          </Card>
        </div>
        
        <div className="flex justify-center">
          <Button 
            size="lg" 
            onClick={handleGetStarted}
            disabled={isLoading}
          >
            {isLoading ? 'Loading...' : 'Get Started'}
          </Button>
        </div>
      </div>
    </main>
  )
}