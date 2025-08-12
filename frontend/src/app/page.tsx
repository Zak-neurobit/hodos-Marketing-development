'use client'

import { useState } from 'react'
import Link from 'next/link'
import { 
  BarChart3, 
  Bot, 
  Globe, 
  Zap, 
  Users, 
  Shield,
  ArrowRight,
  CheckCircle,
  TrendingUp,
  Target,
  Sparkles,
  Brain
} from 'lucide-react'

export default function HomePage() {
  const [email, setEmail] = useState('')

  const features = [
    {
      icon: <Bot className="w-6 h-6" />,
      title: "AI-Powered Content",
      description: "Generate engaging content with advanced AI that understands your brand voice"
    },
    {
      icon: <Globe className="w-6 h-6" />,
      title: "Multi-Platform Campaigns",
      description: "Manage Facebook, Google, LinkedIn, and TikTok campaigns from one dashboard"
    },
    {
      icon: <BarChart3 className="w-6 h-6" />,
      title: "Real-Time Analytics",
      description: "Track performance metrics and ROI across all your marketing channels"
    },
    {
      icon: <Zap className="w-6 h-6" />,
      title: "Smart Optimization",
      description: "AI-driven recommendations to improve campaign performance automatically"
    },
    {
      icon: <Users className="w-6 h-6" />,
      title: "Team Collaboration",
      description: "Work together with your team in shared workspaces with role-based access"
    },
    {
      icon: <Shield className="w-6 h-6" />,
      title: "Enterprise Security",
      description: "Bank-level encryption and security to protect your marketing data"
    }
  ]

  const stats = [
    { label: "Campaign Performance", value: "+127%", icon: <TrendingUp className="w-5 h-5" /> },
    { label: "Cost Reduction", value: "-43%", icon: <Target className="w-5 h-5" /> },
    { label: "Time Saved", value: "72hrs/mo", icon: <Sparkles className="w-5 h-5" /> },
    { label: "AI Accuracy", value: "98.7%", icon: <Brain className="w-5 h-5" /> }
  ]

  return (
    <main className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
      {/* Navigation */}
      <nav className="flex items-center justify-between px-6 py-4 max-w-7xl mx-auto">
        <div className="flex items-center space-x-2">
          <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center">
            <Zap className="w-6 h-6 text-white" />
          </div>
          <span className="text-xl font-bold">HODOS Marketing</span>
        </div>
        <div className="flex items-center space-x-6">
          <Link href="/features" className="text-gray-600 hover:text-gray-900">Features</Link>
          <Link href="/pricing" className="text-gray-600 hover:text-gray-900">Pricing</Link>
          <Link href="/docs" className="text-gray-600 hover:text-gray-900">Docs</Link>
          <Link href="/login" className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition">
            Sign In
          </Link>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="px-6 py-20 max-w-7xl mx-auto text-center">
        <div className="inline-flex items-center px-3 py-1 rounded-full bg-blue-100 text-blue-700 text-sm font-medium mb-6">
          <Sparkles className="w-4 h-4 mr-1" />
          Powered by GPT-4 & Advanced AI
        </div>
        
        <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6">
          Marketing Automation
          <br />
          <span className="text-blue-600">Supercharged by AI</span>
        </h1>
        
        <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
          Create, optimize, and scale your marketing campaigns across all platforms 
          with the power of artificial intelligence. Save time, reduce costs, and 
          achieve better results.
        </p>
        
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-12">
          <Link 
            href="/signup" 
            className="bg-blue-600 text-white px-8 py-3 rounded-lg hover:bg-blue-700 transition flex items-center"
          >
            Start Free Trial
            <ArrowRight className="w-5 h-5 ml-2" />
          </Link>
          <Link 
            href="/demo" 
            className="border border-gray-300 px-8 py-3 rounded-lg hover:bg-gray-50 transition"
          >
            Watch Demo
          </Link>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mb-20">
          {stats.map((stat, index) => (
            <div key={index} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
              <div className="flex items-center justify-center text-blue-600 mb-2">
                {stat.icon}
              </div>
              <div className="text-2xl font-bold text-gray-900">{stat.value}</div>
              <div className="text-sm text-gray-600">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features Grid */}
      <section className="px-6 py-20 bg-gray-50">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Everything You Need to Succeed
            </h2>
            <p className="text-lg text-gray-600 max-w-2xl mx-auto">
              Our comprehensive platform provides all the tools and insights you need 
              to run successful marketing campaigns.
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <div key={index} className="bg-white p-6 rounded-xl shadow-sm hover:shadow-md transition">
                <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600 mb-4">
                  {feature.icon}
                </div>
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  {feature.title}
                </h3>
                <p className="text-gray-600">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="px-6 py-20">
        <div className="max-w-4xl mx-auto bg-blue-600 rounded-2xl p-12 text-center text-white">
          <h2 className="text-3xl font-bold mb-4">
            Ready to Transform Your Marketing?
          </h2>
          <p className="text-xl mb-8 opacity-90">
            Join thousands of businesses already using HODOS to achieve 
            extraordinary marketing results.
          </p>
          
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 max-w-md mx-auto">
            <input
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-4 py-3 rounded-lg text-gray-900 placeholder-gray-500"
            />
            <button className="w-full sm:w-auto bg-white text-blue-600 px-6 py-3 rounded-lg font-semibold hover:bg-gray-100 transition">
              Get Started
            </button>
          </div>
          
          <div className="flex items-center justify-center mt-6 space-x-2 text-sm">
            <CheckCircle className="w-4 h-4" />
            <span>14-day free trial</span>
            <span className="mx-2">•</span>
            <CheckCircle className="w-4 h-4" />
            <span>No credit card required</span>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="px-6 py-12 border-t border-gray-200">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between">
          <div className="flex items-center space-x-2 mb-4 md:mb-0">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <Zap className="w-5 h-5 text-white" />
            </div>
            <span className="font-semibold">HODOS Marketing</span>
          </div>
          
          <div className="flex items-center space-x-6 text-sm text-gray-600">
            <Link href="/privacy" className="hover:text-gray-900">Privacy</Link>
            <Link href="/terms" className="hover:text-gray-900">Terms</Link>
            <Link href="/security" className="hover:text-gray-900">Security</Link>
            <Link href="/contact" className="hover:text-gray-900">Contact</Link>
          </div>
          
          <div className="text-sm text-gray-600 mt-4 md:mt-0">
            © 2024 HODOS Marketing. All rights reserved.
          </div>
        </div>
      </footer>
    </main>
  )
}