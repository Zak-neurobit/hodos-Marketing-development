'use client'

import { useState, useEffect, useRef } from 'react'
import Link from 'next/link'
import { 
  Bot, 
  Zap, 
  ArrowRight,
  CheckCircle,
  TrendingUp,
  Target,
  Sparkles,
  Brain,
  Shield,
  Globe,
  Users,
  BarChart3,
  Rocket,
  Star,
  Activity,
  Cpu,
  Database,
  Network,
  Award,
  Eye,
  Crown,
  Gavel,
  Scale,
  Briefcase,
  MessageSquare,
  BarChart,
  Layers,
  Play,
  Infinity
} from 'lucide-react'
import { LuxuryCard } from '@/components/ui/luxury-card'
import { GoldenButton } from '@/components/ui/golden-button'

export default function HomePage() {
  const [email, setEmail] = useState('')
  const [currentStat, setCurrentStat] = useState(0)
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 })
  const [scrollY, setScrollY] = useState(0)
  const [countUp, setCountUp] = useState({ agents: 0, revenue: 0, clients: 0, uptime: 0 })
  const heroRef = useRef<HTMLDivElement>(null)

  // Revolutionary animations and interactions
  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({ x: e.clientX, y: e.clientY })
    }

    const handleScroll = () => {
      setScrollY(window.scrollY)
    }

    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('scroll', handleScroll)

    return () => {
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('scroll', handleScroll)
    }
  }, [])

  // Count-up animation for metrics
  useEffect(() => {
    const timer = setTimeout(() => {
      setCountUp({
        agents: 65,
        revenue: 847,
        clients: 234,
        uptime: 99.99
      })
    }, 1000)

    return () => clearTimeout(timer)
  }, [])

  // Animated stats rotation with silk-smooth transitions
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentStat((prev) => (prev + 1) % 4)
    }, 4000)
    return () => clearInterval(interval)
  }, [])

  const revolutionaryStats = [
    { 
      label: "AI Agents", 
      value: countUp.agents.toString(), 
      icon: <Bot className="w-10 h-10" />, 
      color: "text-[hsl(var(--lapis-lazuli))]",
      description: "Revolutionary AI workforce"
    },
    { 
      label: "Revenue Impact", 
      value: `+${countUp.revenue}%`, 
      icon: <TrendingUp className="w-10 h-10" />, 
      color: "text-[hsl(var(--gold))]",
      description: "Average client growth"
    },
    { 
      label: "Luxury Features", 
      value: "∞", 
      icon: <Infinity className="w-10 h-10" />, 
      color: "text-[hsl(var(--champagne-gold))]",
      description: "Limitless possibilities"
    },
    { 
      label: "Uptime", 
      value: `${countUp.uptime}%`, 
      icon: <Zap className="w-10 h-10" />, 
      color: "text-[hsl(var(--royal-blue))]",
      description: "Maximum reliability"
    }
  ]

  const luxuryFeatures = [
    {
      icon: <Sparkles className="w-8 h-8" />,
      title: "Revolutionary UI/UX",
      description: "The most advanced interface ever created for enterprise software. Every interaction is silk-smooth.",
      tag: "REVOLUTIONARY",
      gradient: "from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--royal-blue))]"
    },
    {
      icon: <Brain className="w-8 h-8" />,
      title: "AI Marketing Intelligence",
      description: "65+ AI agents working 24/7 to maximize your marketing ROI with predictive analytics.",
      tag: "INTELLIGENT",
      gradient: "from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))]"
    },
    {
      icon: <Crown className="w-8 h-8" />,
      title: "Luxury Enterprise Platform",
      description: "Built for the most demanding enterprises. No compromise on performance or elegance.",
      tag: "LUXURY",
      gradient: "from-[hsl(var(--royal-blue))] to-[hsl(var(--lapis-lazuli))]"
    },
    {
      icon: <Rocket className="w-8 h-8" />,
      title: "Instant Performance",
      description: "60fps animations everywhere. Loading times that feel instantaneous. Pure performance.",
      tag: "INSTANT",
      gradient: "from-[hsl(var(--champagne-gold))] to-[hsl(var(--gold))]"
    },
    {
      icon: <Shield className="w-8 h-8" />,
      title: "Enterprise Security",
      description: "Military-grade encryption with complete data sovereignty. Your law firm's data never leaves your control.",
      tag: "SECURE",
      gradient: "from-[hsl(var(--navy))] to-[hsl(var(--lapis-lazuli))]"
    },
    {
      icon: <Target className="w-8 h-8" />,
      title: "Precision Targeting",
      description: "AI-powered targeting that identifies high-value clients with surgical precision and converts at 10x industry rates.",
      tag: "PRECISE",
      gradient: "from-[hsl(var(--gold))] to-[hsl(var(--royal-blue))]"
    }
  ]

  const liveMetrics = [
    { 
      label: "Revenue Growth", 
      value: `+${countUp.revenue}%`, 
      icon: <TrendingUp className="w-6 h-6" />, 
      trend: "up",
      description: "Average client increase"
    },
    { 
      label: "Active Users", 
      value: `${countUp.clients}K+`, 
      icon: <Users className="w-6 h-6" />, 
      trend: "up",
      description: "Legal professionals"
    },
    { 
      label: "Platform Uptime", 
      value: `${countUp.uptime}%`, 
      icon: <Shield className="w-6 h-6" />, 
      trend: "perfect",
      description: "Enterprise reliability"
    },
    { 
      label: "Client Satisfaction", 
      value: "100%", 
      icon: <Star className="w-6 h-6" />, 
      trend: "perfect",
      description: "Perfect rating"
    }
  ]

  return (
    <main className="relative min-h-screen overflow-hidden bg-gradient-to-br from-[#0f1420] via-[#192d5c] to-[#0f1420]">
      {/* Living Gradient Background - Lapis Lazuli */}
      <div className="fixed inset-0 bg-gradient-to-br from-[#192d5c]/20 via-[#0f1420] to-[#192d5c]/20 -z-20" />
      
      {/* Parallax Background Elements */}
      <div 
        className="fixed inset-0 -z-10 opacity-20"
        style={{
          transform: `translateY(${scrollY * 0.5}px)`
        }}
      >
        <div className="absolute top-[20%] left-[10%] w-96 h-96 bg-gradient-radial from-[hsl(var(--lapis-lazuli)/0.3)] to-transparent rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-[20%] right-[10%] w-80 h-80 bg-gradient-radial from-[hsl(var(--gold)/0.3)] to-transparent rounded-full blur-3xl animate-pulse" 
             style={{ animationDelay: '2s' }} />
        <div className="absolute top-[50%] right-[20%] w-64 h-64 bg-gradient-radial from-[hsl(var(--royal-blue)/0.2)] to-transparent rounded-full blur-2xl animate-pulse" 
             style={{ animationDelay: '4s' }} />
      </div>

      {/* Revolutionary Hero Section */}
      <section 
        ref={heroRef}
        className="relative min-h-screen flex items-center justify-center px-6 py-20"
      >
        {/* Hero Content */}
        <div className="relative max-w-7xl mx-auto w-full">
          <div className="text-center stagger-fade-in">
            
            {/* HODOS Logo */}
            <div className="flex justify-center mb-8">
              <img 
                src="/hodos-logo.png" 
                alt="HODOS AI Marketing" 
                className="h-32 w-auto drop-shadow-2xl"
              />
            </div>
            
            {/* Status Indicator */}
            <LuxuryCard 
              variant="glass" 
              className="inline-flex items-center px-6 py-3 mb-8 border border-[#FFD700]/30 bg-[#192d5c]/30 backdrop-blur-lg"
            >
              <div className="flex items-center space-x-3">
                <div className="w-3 h-3 bg-gradient-to-r from-[#FFD700] to-[#F4E4C1] rounded-full pulse-luxury" />
                <Zap className="w-5 h-5 text-[#FFD700]" />
                <span className="font-heading font-semibold text-white">
                  System Online • {countUp.agents} AI Agents Active
                </span>
              </div>
            </LuxuryCard>
            
            {/* Revolutionary Headline */}
            <div className="space-y-8 mb-12">
              <h1 className="font-display text-6xl md:text-8xl lg:text-9xl leading-none">
                <span className="block text-white mt-2">
                  AI Marketing
                </span>
                <span className="block bg-gradient-to-r from-[#FFD700] via-[#F4E4C1] to-[#FFD700] bg-clip-text text-transparent mt-2">
                  Revolution
                </span>
              </h1>
              
              <p className="text-xl md:text-2xl text-[hsl(var(--foreground)/0.8)] max-w-4xl mx-auto leading-relaxed font-body">
                The most advanced luxury marketing platform ever created. 
                <br className="hidden md:block" />
                <span className="font-semibold text-[hsl(var(--lapis-lazuli))]">{countUp.agents} AI Agents</span> • 
                <span className="font-semibold text-[hsl(var(--gold))]"> {countUp.revenue}% Growth</span> • 
                <span className="font-semibold text-[hsl(var(--royal-blue))]"> Enterprise Ready</span>
              </p>
            </div>

            {/* Rotating Revolutionary Stats */}
            <div className="flex justify-center mb-12">
              <LuxuryCard 
                variant="floating" 
                glow="gold" 
                className="p-8 max-w-md w-full breathing"
              >
                <div className="flex items-center space-x-6">
                  <div className={`${revolutionaryStats[currentStat].color} transition-all duration-[var(--duration-luxurious)]`}>
                    {revolutionaryStats[currentStat].icon}
                  </div>
                  <div className="text-left">
                    <div className="text-4xl font-bold font-heading text-[hsl(var(--foreground))] mb-1">
                      {revolutionaryStats[currentStat].value}
                    </div>
                    <div className="text-lg font-medium text-[hsl(var(--foreground))]">
                      {revolutionaryStats[currentStat].label}
                    </div>
                    <div className="text-sm text-[hsl(var(--foreground)/0.7)] mt-1">
                      {revolutionaryStats[currentStat].description}
                    </div>
                  </div>
                </div>
              </LuxuryCard>
            </div>

            {/* Luxury CTA Buttons */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-6">
              <Link href="/dashboard">
                <GoldenButton 
                  variant="liquid" 
                  size="lg"
                  icon={<Rocket className="w-6 h-6" />}
                  iconPosition="left"
                  className="group"
                >
                  <span>Launch Executive Dashboard</span>
                  <ArrowRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
                </GoldenButton>
              </Link>
              
              <Link href="/agents">
                <GoldenButton 
                  variant="luxury" 
                  size="lg"
                  icon={<Play className="w-5 h-5" />}
                  iconPosition="left"
                >
                  Explore AI Agents
                </GoldenButton>
              </Link>
            </div>
          </div>
        </div>

        {/* Floating Luxury Particles */}
        <div className="absolute top-[20%] left-[10%] w-4 h-4 bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] rounded-full blur-sm animate-pulse opacity-60" />
        <div className="absolute top-[30%] right-[15%] w-3 h-3 bg-gradient-to-r from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--royal-blue))] rounded-full blur-sm animate-pulse delay-1000 opacity-60" />
        <div className="absolute bottom-[25%] left-[20%] w-5 h-5 bg-gradient-to-r from-[hsl(var(--royal-blue))] to-[hsl(var(--gold))] rounded-full blur-sm animate-pulse delay-2000 opacity-40" />
        <div className="absolute bottom-[35%] right-[10%] w-2 h-2 bg-gradient-to-r from-[hsl(var(--champagne-gold))] to-[hsl(var(--lapis-lazuli))] rounded-full blur-sm animate-pulse delay-3000 opacity-60" />
      </section>

      {/* Revolutionary Luxury Features */}
      <section className="relative px-6 py-32">
        <div className="max-w-7xl mx-auto">
          {/* Section Header */}
          <div className="text-center mb-20 stagger-fade-in">
            <h2 className="font-heading text-5xl md:text-6xl font-bold mb-6">
              Revolutionary <span className="bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] bg-clip-text text-transparent">Features</span>
            </h2>
            <p className="text-xl text-[hsl(var(--foreground)/0.8)] max-w-3xl mx-auto leading-relaxed">
              The most advanced marketing intelligence platform ever created. 
              Every feature designed to perfection with luxury-grade UX.
            </p>
          </div>
          
          {/* Luxury Feature Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8 stagger-fade-in">
            {luxuryFeatures.map((feature, index) => (
              <LuxuryCard 
                key={index}
                variant="floating"
                shimmer={index % 2 === 0}
                glow="gold"
                className="group p-8 h-full"
              >
                <div className="space-y-6">
                  {/* Feature Tag */}
                  <div className="flex items-center justify-between">
                    <div className={`inline-flex px-3 py-1 text-xs font-bold tracking-wider rounded-full bg-gradient-to-r ${feature.gradient} text-white shadow-lg`}>
                      {feature.tag}
                    </div>
                    <div className={`p-3 rounded-xl bg-gradient-to-br ${feature.gradient} text-white shadow-lg group-hover:scale-110 transition-transform duration-300`}>
                      {feature.icon}
                    </div>
                  </div>
                  
                  {/* Feature Content */}
                  <div className="space-y-3">
                    <h3 className="text-2xl font-heading font-bold text-[hsl(var(--foreground))] group-hover:text-[hsl(var(--gold))] transition-colors">
                      {feature.title}
                    </h3>
                    <p className="text-[hsl(var(--foreground)/0.8)] leading-relaxed">
                      {feature.description}
                    </p>
                  </div>
                </div>
              </LuxuryCard>
            ))}
          </div>
        </div>
      </section>

      {/* Live Luxury Metrics */}
      <section className="relative px-6 py-32 bg-gradient-to-br from-[hsl(var(--pearl))] to-[hsl(var(--silk))]">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16 stagger-fade-in">
            <LuxuryCard variant="glass" className="inline-flex items-center px-6 py-3 mb-8">
              <Activity className="w-6 h-6 mr-3 text-[hsl(var(--gold))]" />
              <span className="font-heading font-semibold">Live Platform Performance</span>
            </LuxuryCard>
            <h2 className="font-heading text-4xl md:text-5xl font-bold mb-4">
              Real-Time <span className="bg-gradient-to-r from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--gold))] bg-clip-text text-transparent">Excellence</span>
            </h2>
            <p className="text-lg text-[hsl(var(--foreground)/0.8)]">
              Live metrics from law firms already dominating their markets
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            {liveMetrics.map((metric, index) => (
              <LuxuryCard 
                key={index}
                variant="floating"
                glow={metric.trend === 'perfect' ? 'gold' : 'lapis'}
                className={`p-8 text-center ${metric.trend === 'perfect' ? 'breathing' : ''}`}
              >
                <div className={`flex items-center justify-center mb-4 ${
                  metric.trend === 'perfect' 
                    ? 'text-[hsl(var(--gold))]' 
                    : metric.trend === 'up' 
                      ? 'text-emerald-500' 
                      : 'text-[hsl(var(--lapis-lazuli))]'
                }`}>
                  {metric.icon}
                </div>
                <div className="text-4xl font-heading font-bold text-[hsl(var(--foreground))] mb-2">
                  {metric.value}
                </div>
                <div className="text-lg font-medium text-[hsl(var(--foreground))] mb-1">
                  {metric.label}
                </div>
                <div className="text-sm text-[hsl(var(--foreground)/0.6)]">
                  {metric.description}
                </div>
                <div className={`mt-4 h-1 rounded-full ${
                  metric.trend === 'perfect' 
                    ? 'bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))]' 
                    : 'bg-gradient-to-r from-emerald-400 to-emerald-500'
                } pulse-luxury`} />
              </LuxuryCard>
            ))}
          </div>
        </div>
      </section>

      {/* Luxury CTA Section */}
      <section className="relative px-6 py-32 overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-[hsl(var(--lapis-lazuli)/0.1)] via-transparent to-[hsl(var(--gold)/0.1)]" />
        <div className="relative max-w-4xl mx-auto text-center">
          <div className="stagger-fade-in space-y-12">
            <LuxuryCard variant="glass" className="inline-flex items-center px-6 py-3">
              <Crown className="w-6 h-6 text-[hsl(var(--gold))] mr-3" />
              <span className="font-heading font-semibold">Ready for Market Domination?</span>
            </LuxuryCard>
            
            <div className="space-y-6">
              <h2 className="font-heading text-5xl md:text-6xl font-bold">
                Transform Your <span className="bg-gradient-to-r from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] bg-clip-text text-transparent">Marketing</span>
              </h2>
              
              <p className="text-xl text-[hsl(var(--foreground)/0.8)] max-w-3xl mx-auto leading-relaxed">
                Join the elite law firms already using HODOS AI to achieve unprecedented growth. 
                Experience the platform that will define the next decade of legal marketing.
              </p>
            </div>
            
            {/* Luxury Email Capture */}
            <LuxuryCard variant="floating" glow="gold" className="p-8 max-w-2xl mx-auto">
              <div className="space-y-6">
                <div className="flex flex-col sm:flex-row gap-4">
                  <input
                    type="email"
                    placeholder="Enter your firm's email address"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="flex-1 px-6 py-4 rounded-xl surface-luxury border-0 focus:ring-2 focus:ring-[hsl(var(--gold)/0.5)] focus:outline-none font-body placeholder:text-[hsl(var(--foreground)/0.5)]"
                  />
                  <GoldenButton
                    variant="liquid"
                    size="lg"
                    icon={<Rocket className="w-5 h-5" />}
                    iconPosition="left"
                    onClick={() => console.log('CTA clicked:', email)}
                  >
                    Launch Platform
                  </GoldenButton>
                </div>
                
                {/* Trust Indicators */}
                <div className="flex items-center justify-center space-x-8 text-sm text-[hsl(var(--foreground)/0.7)]">
                  <div className="flex items-center">
                    <CheckCircle className="w-4 h-4 text-emerald-500 mr-2" />
                    Enterprise Security
                  </div>
                  <div className="flex items-center">
                    <CheckCircle className="w-4 h-4 text-emerald-500 mr-2" />
                    Instant Access
                  </div>
                  <div className="flex items-center">
                    <CheckCircle className="w-4 h-4 text-emerald-500 mr-2" />
                    24/7 Excellence
                  </div>
                </div>
              </div>
            </LuxuryCard>
          </div>
        </div>
      </section>

      {/* Luxury Footer */}
      <footer className="relative px-6 py-16 border-t border-[hsl(var(--border)/0.3)] surface-glass">
        <div className="max-w-7xl mx-auto">
          <div className="flex flex-col md:flex-row items-center justify-between space-y-8 md:space-y-0">
            
            {/* Logo & Brand */}
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 surface-luxury rounded-xl flex items-center justify-center border-morph">
                <div className="w-6 h-6 bg-gradient-to-br from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--gold))] rounded-md flex items-center justify-center">
                  <div className="w-4 h-4 bg-gradient-to-br from-[hsl(var(--gold))] to-[hsl(var(--champagne-gold))] rounded-sm" />
                </div>
              </div>
              <div>
                <div className="font-heading font-bold text-2xl bg-gradient-to-r from-[hsl(var(--lapis-lazuli))] to-[hsl(var(--gold))] bg-clip-text text-transparent">
                  HODOS
                </div>
                <div className="text-sm text-[hsl(var(--foreground)/0.7)] font-medium">
                  AI Marketing Revolution
                </div>
              </div>
            </div>
            
            {/* Navigation Links */}
            <div className="flex items-center space-x-8">
              {[
                { href: "/privacy", label: "Privacy" },
                { href: "/terms", label: "Terms" },
                { href: "/security", label: "Security" },
                { href: "/contact", label: "Contact" }
              ].map((link) => (
                <Link 
                  key={link.href}
                  href={link.href} 
                  className="text-[hsl(var(--foreground)/0.7)] hover:text-[hsl(var(--gold))] transition-colors duration-300 font-medium magnetic"
                >
                  {link.label}
                </Link>
              ))}
            </div>
            
            {/* Company Info */}
            <div className="text-center md:text-right space-y-1">
              <div className="font-heading font-semibold text-[hsl(var(--foreground))]">
                © 2025 HODOS AI
              </div>
              <div className="text-sm text-[hsl(var(--foreground)/0.6)]">
                {countUp.agents} AI Agents • Enterprise Grade • Revolutionary
              </div>
            </div>
          </div>
        </div>
      </footer>
    </main>
  )
}