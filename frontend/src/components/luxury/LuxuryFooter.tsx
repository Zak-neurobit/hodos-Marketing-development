'use client'

import { motion } from 'framer-motion'
import Link from 'next/link'
import { 
  Mail, Phone, MapPin, Linkedin, Twitter, Instagram, Youtube,
  ArrowUpRight, Crown, Shield, Award, Globe
} from 'lucide-react'

export default function LuxuryFooter() {
  const currentYear = new Date().getFullYear()
  
  const footerLinks = {
    services: [
      { label: 'Strategic Excellence', href: '/services/strategy' },
      { label: 'Digital Transformation', href: '/services/digital' },
      { label: 'Campaign Orchestration', href: '/services/campaigns' },
      { label: 'AI Intelligence', href: '/services/ai' },
      { label: 'Brand Architecture', href: '/services/brand' }
    ],
    company: [
      { label: 'About HODOS', href: '/about' },
      { label: 'Case Studies', href: '/case-studies' },
      { label: 'Executive Team', href: '/team' },
      { label: 'Careers', href: '/careers' },
      { label: 'Press', href: '/press' }
    ],
    resources: [
      { label: 'Blog', href: '/blog' },
      { label: 'Whitepapers', href: '/resources/whitepapers' },
      { label: 'Webinars', href: '/resources/webinars' },
      { label: 'API Docs', href: '/developers' },
      { label: 'Support', href: '/support' }
    ]
  }
  
  const socialLinks = [
    { icon: Linkedin, href: 'https://linkedin.com', label: 'LinkedIn' },
    { icon: Twitter, href: 'https://twitter.com', label: 'Twitter' },
    { icon: Instagram, href: 'https://instagram.com', label: 'Instagram' },
    { icon: Youtube, href: 'https://youtube.com', label: 'YouTube' }
  ]
  
  return (
    <footer className="relative bg-black border-t border-white/10">
      {/* Top Section */}
      <div className="relative">
        <div className="absolute inset-0 bg-gradient-to-b from-black via-zinc-950 to-black" />
        
        <div className="relative max-w-7xl mx-auto px-6 py-20">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-12">
            {/* Brand Column */}
            <div className="lg:col-span-1 space-y-6">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.6 }}
              >
                <div className="flex items-center space-x-3 mb-6">
                  <div className="w-12 h-12 bg-gradient-to-br from-gold-400 to-gold-600 rounded-lg flex items-center justify-center">
                    <Crown className="w-6 h-6 text-black" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-serif text-white">HODOS</h3>
                    <p className="text-xs text-gold-400 tracking-widest">LUXURY MARKETING</p>
                  </div>
                </div>
                
                <p className="text-white/60 leading-relaxed">
                  The world's most sophisticated marketing platform for elite law firms.
                  Where excellence meets innovation.
                </p>
                
                {/* Trust Badges */}
                <div className="flex space-x-4 pt-4">
                  <div className="p-2 bg-white/5 rounded-lg border border-white/10">
                    <Shield className="w-5 h-5 text-gold-400" />
                  </div>
                  <div className="p-2 bg-white/5 rounded-lg border border-white/10">
                    <Award className="w-5 h-5 text-gold-400" />
                  </div>
                  <div className="p-2 bg-white/5 rounded-lg border border-white/10">
                    <Globe className="w-5 h-5 text-gold-400" />
                  </div>
                </div>
              </motion.div>
            </div>
            
            {/* Links Columns */}
            <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-3 gap-8">
              {Object.entries(footerLinks).map(([category, links], categoryIndex) => (
                <motion.div
                  key={category}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.6, delay: categoryIndex * 0.1 }}
                >
                  <h4 className="text-gold-400 font-medium mb-4 tracking-wider capitalize">
                    {category}
                  </h4>
                  <ul className="space-y-3">
                    {links.map((link) => (
                      <li key={link.href}>
                        <Link
                          href={link.href}
                          className="text-white/60 hover:text-white transition-colors duration-300 text-sm flex items-center group"
                        >
                          <span>{link.label}</span>
                          <ArrowUpRight className="w-3 h-3 ml-1 opacity-0 group-hover:opacity-100 transition-opacity" />
                        </Link>
                      </li>
                    ))}
                  </ul>
                </motion.div>
              ))}
            </div>
            
            {/* Contact Column */}
            <div className="lg:col-span-1">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.6, delay: 0.3 }}
                className="space-y-6"
              >
                <h4 className="text-gold-400 font-medium tracking-wider">CONTACT</h4>
                
                <div className="space-y-4">
                  <a
                    href="tel:+1-800-HODOS-AI"
                    className="flex items-center space-x-3 text-white/60 hover:text-white transition-colors"
                  >
                    <Phone className="w-4 h-4" />
                    <span className="text-sm">1-800-HODOS-AI</span>
                  </a>
                  
                  <a
                    href="mailto:luxury@hodos.ai"
                    className="flex items-center space-x-3 text-white/60 hover:text-white transition-colors"
                  >
                    <Mail className="w-4 h-4" />
                    <span className="text-sm">luxury@hodos.ai</span>
                  </a>
                  
                  <div className="flex items-start space-x-3 text-white/60">
                    <MapPin className="w-4 h-4 mt-0.5" />
                    <span className="text-sm">
                      One World Trade Center<br />
                      New York, NY 10007
                    </span>
                  </div>
                </div>
                
                {/* Social Links */}
                <div className="flex space-x-3 pt-4">
                  {socialLinks.map((social) => {
                    const Icon = social.icon
                    return (
                      <a
                        key={social.label}
                        href={social.href}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="w-10 h-10 rounded-full bg-white/5 border border-white/10 flex items-center justify-center hover:bg-white/10 hover:border-gold-400/30 transition-all duration-300 group"
                        aria-label={social.label}
                      >
                        <Icon className="w-4 h-4 text-white/60 group-hover:text-gold-400 transition-colors" />
                      </a>
                    )
                  })}
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </div>
      
      {/* Bottom Section */}
      <div className="border-t border-white/10 bg-black/50 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-6 py-6">
          <div className="flex flex-col md:flex-row items-center justify-between space-y-4 md:space-y-0">
            <div className="flex flex-col md:flex-row items-center space-y-2 md:space-y-0 md:space-x-6">
              <p className="text-sm text-white/40">
                © {currentYear} HODOS AI. All rights reserved.
              </p>
              
              <div className="flex items-center space-x-6">
                <Link href="/privacy" className="text-sm text-white/40 hover:text-white/60 transition-colors">
                  Privacy Policy
                </Link>
                <Link href="/terms" className="text-sm text-white/40 hover:text-white/60 transition-colors">
                  Terms of Service
                </Link>
                <Link href="/security" className="text-sm text-white/40 hover:text-white/60 transition-colors">
                  Security
                </Link>
              </div>
            </div>
            
            <div className="flex items-center space-x-2 text-sm text-white/40">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
              <span>All Systems Operational</span>
            </div>
          </div>
        </div>
      </div>
      
      {/* Luxury Accent Line */}
      <div className="h-px bg-gradient-to-r from-transparent via-gold-400 to-transparent" />
    </footer>
  )
}