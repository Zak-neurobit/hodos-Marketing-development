'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  TrendingUp, Globe, Target, BarChart, Users, Shield,
  Zap, Brain, Sparkles, Crown, Rocket, Award
} from 'lucide-react'

const services = [
  {
    id: 'strategy',
    title: 'Strategic Excellence',
    subtitle: 'Market Domination',
    description: 'Elite positioning strategies that establish your law firm as the undisputed market leader.',
    icon: Crown,
    color: 'from-gold-400 to-gold-600',
    features: ['Competitor Analysis', 'Market Research', 'Brand Positioning', 'Growth Strategy'],
    price: '$25,000',
    duration: 'Monthly'
  },
  {
    id: 'digital',
    title: 'Digital Transformation',
    subtitle: 'Luxury Digital Presence',
    description: 'Create a digital presence that matches the prestige of your practice.',
    icon: Globe,
    color: 'from-blue-400 to-purple-600',
    features: ['Website Design', 'SEO Optimization', 'Content Strategy', 'Social Media'],
    price: '$50,000',
    duration: 'Quarterly'
  },
  {
    id: 'campaigns',
    title: 'Campaign Orchestration',
    subtitle: 'Multi-Channel Mastery',
    description: 'Sophisticated campaigns across every platform that matters.',
    icon: Rocket,
    color: 'from-purple-400 to-pink-600',
    features: ['Google Ads', 'Meta Campaigns', 'LinkedIn Outreach', 'TikTok Strategy'],
    price: '$100,000',
    duration: 'Campaign'
  },
  {
    id: 'ai',
    title: 'AI Intelligence',
    subtitle: 'Predictive Analytics',
    description: 'Leverage 65+ AI agents for unprecedented marketing intelligence.',
    icon: Brain,
    color: 'from-emerald-400 to-cyan-600',
    features: ['AI Optimization', 'Predictive Modeling', 'Automated Bidding', 'Smart Targeting'],
    price: '$75,000',
    duration: 'Quarterly'
  },
  {
    id: 'brand',
    title: 'Brand Architecture',
    subtitle: 'Luxury Branding',
    description: 'Build a brand that commands respect and premium fees.',
    icon: Award,
    color: 'from-rose-400 to-orange-600',
    features: ['Visual Identity', 'Brand Guidelines', 'Messaging Framework', 'Brand Story'],
    price: '$150,000',
    duration: 'Project'
  },
  {
    id: 'performance',
    title: 'Performance Marketing',
    subtitle: 'ROI Maximization',
    description: 'Data-driven campaigns that deliver measurable results.',
    icon: BarChart,
    color: 'from-indigo-400 to-blue-600',
    features: ['Conversion Optimization', 'A/B Testing', 'Analytics Setup', 'ROI Tracking'],
    price: '$35,000',
    duration: 'Monthly'
  }
]

export default function ServicesShowcase() {
  const [selectedService, setSelectedService] = useState(services[0])
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null)
  
  return (
    <div className="space-y-12">
      {/* Service Selector */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {services.map((service, index) => {
          const Icon = service.icon
          return (
            <motion.button
              key={service.id}
              onClick={() => setSelectedService(service)}
              onMouseEnter={() => setHoveredIndex(index)}
              onMouseLeave={() => setHoveredIndex(null)}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className={`relative p-6 rounded-xl border transition-all duration-300 ${
                selectedService.id === service.id
                  ? 'bg-white/10 border-gold-400 shadow-2xl'
                  : 'bg-white/5 border-white/10 hover:bg-white/10'
              }`}
            >
              <div className="flex flex-col items-center space-y-3">
                <div className={`p-3 rounded-lg bg-gradient-to-br ${service.color} shadow-lg`}>
                  <Icon className="w-6 h-6 text-white" />
                </div>
                <span className="text-sm font-medium text-white text-center">
                  {service.title.split(' ')[0]}
                </span>
              </div>
              
              {/* Selection Indicator */}
              {selectedService.id === service.id && (
                <motion.div
                  layoutId="serviceIndicator"
                  className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-12 h-1 bg-gradient-to-r from-gold-400 to-gold-600 rounded-full"
                />
              )}
            </motion.button>
          )
        })}
      </div>
      
      {/* Service Details */}
      <AnimatePresence mode="wait">
        <motion.div
          key={selectedService.id}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          transition={{ duration: 0.5 }}
          className="grid grid-cols-1 lg:grid-cols-2 gap-12"
        >
          {/* Left: Service Info */}
          <div className="space-y-6">
            <div>
              <motion.h3 
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 }}
                className="text-3xl font-serif text-white mb-2"
              >
                {selectedService.title}
              </motion.h3>
              <motion.p 
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.2 }}
                className="text-gold-400 text-lg"
              >
                {selectedService.subtitle}
              </motion.p>
            </div>
            
            <motion.p 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
              className="text-white/80 text-lg leading-relaxed"
            >
              {selectedService.description}
            </motion.p>
            
            <div className="space-y-3">
              <h4 className="text-white font-medium">Included Features:</h4>
              {selectedService.features.map((feature, index) => (
                <motion.div
                  key={feature}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.4 + index * 0.1 }}
                  className="flex items-center space-x-3"
                >
                  <div className="w-6 h-6 rounded-full bg-gradient-to-r from-gold-400 to-gold-600 flex items-center justify-center">
                    <Sparkles className="w-3 h-3 text-black" />
                  </div>
                  <span className="text-white/70">{feature}</span>
                </motion.div>
              ))}
            </div>
          </div>
          
          {/* Right: Pricing Card */}
          <div className="flex items-center justify-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.3 }}
              whileHover={{ scale: 1.02 }}
              className="relative w-full max-w-sm"
            >
              <div className="absolute inset-0 bg-gradient-to-br from-gold-400 to-gold-600 rounded-2xl blur-2xl opacity-20" />
              <div className="relative bg-black/50 backdrop-blur-xl border border-gold-400/30 rounded-2xl p-8 space-y-6">
                <div className="text-center space-y-2">
                  <p className="text-gold-400 text-sm font-medium tracking-wider">INVESTMENT</p>
                  <p className="text-5xl font-serif text-white">{selectedService.price}</p>
                  <p className="text-white/60">{selectedService.duration}</p>
                </div>
                
                <div className="space-y-3">
                  <button className="w-full py-4 bg-gradient-to-r from-gold-400 to-gold-600 text-black font-medium rounded-lg hover:from-gold-500 hover:to-gold-700 transition-all duration-300 transform hover:scale-105">
                    Schedule Consultation
                  </button>
                  <button className="w-full py-4 border border-white/20 text-white rounded-lg hover:bg-white/10 transition-all duration-300">
                    Download Brochure
                  </button>
                </div>
                
                <div className="pt-4 border-t border-white/10">
                  <p className="text-center text-sm text-white/60">
                    100% Success Rate • 24/7 Support
                  </p>
                </div>
              </div>
            </motion.div>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  )
}