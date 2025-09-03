import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'HODOS AI - Ultimate Law Firm Marketing Platform | 70 AI Agents Working 24/7',
  description: 'The most advanced law firm marketing platform ever created. 70 AI agents, 15 practice area command centers, real-time revenue intelligence, and complete market domination. See why leading law firms choose HODOS over all competitors.',
  keywords: 'law firm marketing, legal marketing platform, AI agents, personal injury marketing, criminal defense marketing, family law marketing, immigration law marketing, business law marketing, estate planning marketing, legal compliance, case value prediction, settlement forecasting, competitive intelligence, ROI optimization',
  authors: [{ name: 'HODOS Marketing' }],
  openGraph: {
    title: 'HODOS AI - Ultimate Law Firm Marketing Platform',
    description: '70 AI agents working 24/7 to maximize your law firm revenue. Complete practice area command centers, real-time compliance monitoring, and predictive analytics.',
    type: 'website',
    images: [
      {
        url: '/og-law-firm-ultimate.jpg',
        width: 1200,
        height: 630,
        alt: 'HODOS Ultimate Law Firm Platform'
      }
    ]
  },
  twitter: {
    card: 'summary_large_image',
    title: 'HODOS AI - Ultimate Law Firm Marketing Platform',
    description: '70 AI agents, 890% ROI, complete market domination. The platform that crushes all competition.',
  },
  robots: {
    index: true,
    follow: true
  }
}

export default function LawFirmUltimateLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-indigo-900">
      <div className="relative">
        {/* Animated background effects */}
        <div className="fixed inset-0 pointer-events-none">
          <div className="absolute top-20 left-20 w-96 h-96 bg-blue-500/5 rounded-full blur-3xl animate-pulse" />
          <div className="absolute bottom-20 right-20 w-[500px] h-[500px] bg-purple-500/5 rounded-full blur-3xl animate-pulse delay-1000" />
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-indigo-500/3 rounded-full blur-3xl animate-pulse delay-500" />
        </div>
        
        {/* Content */}
        <div className="relative z-10">
          {children}
        </div>
      </div>
    </div>
  )
}