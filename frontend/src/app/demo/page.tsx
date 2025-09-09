"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, Rocket, Users, Target, Zap } from "lucide-react";

export default function DemoPage() {
  const [showOnboarding, setShowOnboarding] = useState(false);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Hero Section */}
      <div className="max-w-6xl mx-auto px-6 py-20">
        <div className="text-center mb-16">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6">
            HODOS Marketing Platform
          </h1>
          <p className="text-xl text-gray-600 mb-12 max-w-3xl mx-auto">
            A modern, marketer-friendly platform that makes marketing simple and effective. 
            No technical knowledge required.
          </p>
        </div>

        {/* Feature Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8 mb-16">
          {/* Modern Dashboard */}
          <Link href="/dashboard" className="group">
            <div className="bg-white rounded-2xl p-8 shadow-lg hover:shadow-xl transition-all transform hover:-translate-y-1">
              <div className="w-14 h-14 bg-blue-500 rounded-xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
                <Zap className="w-7 h-7 text-white" />
              </div>
              <h3 className="text-2xl font-semibold text-gray-900 mb-3">
                Modern Dashboard
              </h3>
              <p className="text-gray-600 mb-4">
                Clean, simple metrics that make sense. See your revenue, visitors, and campaign performance at a glance.
              </p>
              <div className="flex items-center text-blue-600 font-medium">
                View Dashboard
                <ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-2 transition-transform" />
              </div>
            </div>
          </Link>

          {/* Onboarding Wizard */}
          <Link href="/onboarding" className="group">
            <div className="bg-white rounded-2xl p-8 shadow-lg hover:shadow-xl transition-all transform hover:-translate-y-1">
              <div className="w-14 h-14 bg-green-500 rounded-xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
                <Users className="w-7 h-7 text-white" />
              </div>
              <h3 className="text-2xl font-semibold text-gray-900 mb-3">
                Easy Setup Wizard
              </h3>
              <p className="text-gray-600 mb-4">
                Get started in 5 minutes with our step-by-step setup wizard. We'll guide you through everything.
              </p>
              <div className="flex items-center text-green-600 font-medium">
                Start Setup
                <ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-2 transition-transform" />
              </div>
            </div>
          </Link>

          {/* Campaign Wizard */}
          <Link href="/campaigns/new" className="group">
            <div className="bg-white rounded-2xl p-8 shadow-lg hover:shadow-xl transition-all transform hover:-translate-y-1">
              <div className="w-14 h-14 bg-purple-500 rounded-xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
                <Target className="w-7 h-7 text-white" />
              </div>
              <h3 className="text-2xl font-semibold text-gray-900 mb-3">
                Campaign Builder
              </h3>
              <p className="text-gray-600 mb-4">
                Create campaigns with our visual builder. Choose your audience, budget, and channels easily.
              </p>
              <div className="flex items-center text-purple-600 font-medium">
                Create Campaign
                <ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-2 transition-transform" />
              </div>
            </div>
          </Link>
        </div>

        {/* Key Benefits */}
        <div className="bg-white rounded-2xl p-12 shadow-lg">
          <h2 className="text-3xl font-semibold text-gray-900 mb-8 text-center">
            Built for Marketers, Not Developers
          </h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
            <div>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">
                ❌ What We Removed
              </h3>
              <ul className="space-y-3 text-gray-600">
                <li className="flex items-start">
                  <span className="text-red-500 mr-2">•</span>
                  Complex charts and graphs
                </li>
                <li className="flex items-start">
                  <span className="text-red-500 mr-2">•</span>
                  Technical jargon (CTR, CPC, ROAS)
                </li>
                <li className="flex items-start">
                  <span className="text-red-500 mr-2">•</span>
                  Overwhelming options and settings
                </li>
                <li className="flex items-start">
                  <span className="text-red-500 mr-2">•</span>
                  Raw data tables
                </li>
                <li className="flex items-start">
                  <span className="text-red-500 mr-2">•</span>
                  Developer-style interfaces
                </li>
              </ul>
            </div>
            
            <div>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">
                ✅ What We Added
              </h3>
              <ul className="space-y-3 text-gray-600">
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">•</span>
                  Simple, visual metrics
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">•</span>
                  Plain English everywhere
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">•</span>
                  Step-by-step wizards
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">•</span>
                  AI recommendations in simple terms
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">•</span>
                  Quick action buttons
                </li>
              </ul>
            </div>
          </div>
        </div>

        {/* CTA Section */}
        <div className="text-center mt-16">
          <Link href="/dashboard">
            <button className="px-8 py-4 bg-blue-600 text-white text-lg font-semibold rounded-xl hover:bg-blue-700 transition-colors inline-flex items-center gap-3">
              <Rocket className="w-6 h-6" />
              Explore the New Dashboard
            </button>
          </Link>
        </div>
      </div>
    </div>
  );
}