'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { motion } from 'framer-motion'
import { Menu, X, Sparkles, Bot, BarChart, Users, Settings } from 'lucide-react'
import { Button } from '@/components/ui/button'

export default function Header() {
  const [isScrolled, setIsScrolled] = useState(false)
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)
  
  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 10)
    }
    window.addEventListener('scroll', handleScroll)
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])
  
  const navItems = [
    { href: '/dashboard', label: 'Dashboard', icon: BarChart },
    { href: '/agents', label: 'AI Agents', icon: Bot },
    { href: '/campaigns', label: 'Campaigns', icon: Sparkles },
    { href: '/team', label: 'Team', icon: Users },
    { href: '/settings', label: 'Settings', icon: Settings },
  ]
  
  return (
    <motion.header
      initial={{ y: -100 }}
      animate={{ y: 0 }}
      transition={{ duration: 0.6 }}
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        isScrolled 
          ? 'bg-[#192d5c]/95 backdrop-blur-xl border-b border-[#FFD700]/20 shadow-2xl' 
          : 'bg-[#192d5c]/80 backdrop-blur-lg'
      }`}
    >
      <div className="max-w-7xl mx-auto px-6">
        <div className="flex items-center justify-between h-20">
          {/* Logo */}
          <Link href="/" className="flex items-center space-x-3">
            <img 
              src="/hodos-logo.png" 
              alt="HODOS AI Marketing" 
              className="h-12 w-auto"
            />
            <div className="hidden md:block">
              <p className="text-white font-bold text-lg">HODOS</p>
              <p className="text-[#FFD700] text-xs tracking-widest">AI MARKETING</p>
            </div>
          </Link>
          
          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center space-x-8">
            {navItems.map((item) => {
              const Icon = item.icon
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className="flex items-center space-x-2 text-white/80 hover:text-[#FFD700] transition-colors duration-300 group"
                >
                  <Icon className="w-4 h-4 group-hover:scale-110 transition-transform" />
                  <span className="font-medium">{item.label}</span>
                </Link>
              )
            })}
          </nav>
          
          {/* CTA Button */}
          <div className="hidden md:block">
            <Button className="bg-gradient-to-r from-[#FFD700] to-[#F4E4C1] text-[#192d5c] hover:from-[#F4E4C1] hover:to-[#FFD700] font-semibold px-6 py-2 rounded-full shadow-lg hover:shadow-xl transition-all duration-300">
              Get Started
            </Button>
          </div>
          
          {/* Mobile Menu Toggle */}
          <button
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            className="md:hidden p-2 text-white hover:text-[#FFD700] transition-colors"
            aria-label="Menu"
          >
            {isMobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>
      
      {/* Mobile Menu */}
      <motion.div
        initial={{ opacity: 0, height: 0 }}
        animate={{ 
          opacity: isMobileMenuOpen ? 1 : 0,
          height: isMobileMenuOpen ? 'auto' : 0
        }}
        transition={{ duration: 0.3 }}
        className="md:hidden bg-[#192d5c]/95 backdrop-blur-xl border-t border-[#FFD700]/20"
      >
        <nav className="px-6 py-4 space-y-4">
          {navItems.map((item) => {
            const Icon = item.icon
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setIsMobileMenuOpen(false)}
                className="flex items-center space-x-3 text-white/80 hover:text-[#FFD700] transition-colors duration-300 py-2"
              >
                <Icon className="w-5 h-5" />
                <span className="font-medium">{item.label}</span>
              </Link>
            )
          })}
          <Button className="w-full bg-gradient-to-r from-[#FFD700] to-[#F4E4C1] text-[#192d5c] hover:from-[#F4E4C1] hover:to-[#FFD700] font-semibold py-3 rounded-full shadow-lg mt-4">
            Get Started
          </Button>
        </nav>
      </motion.div>
    </motion.header>
  )
}