'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { TrendingUp, Users, Award, DollarSign, ChevronRight, Calendar } from 'lucide-react'

const caseStudies = [
  {
    id: 1,
    client: 'Elite Law Partners',
    industry: 'Corporate Law',
    image: 'https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?w=800&q=80',
    results: {
      revenue: '+847%',
      leads: '+2,340',
      conversion: '+68%',
      roi: '12.3X'
    },
    challenge: 'Struggling to compete with larger firms in digital presence.',
    solution: 'Complete digital transformation with AI-powered targeting.',
    timeline: '6 months',
    investment: '$250K',
    testimonial: 'HODOS transformed our entire approach to marketing. The results speak for themselves.',
    executive: 'Michael Chen, Managing Partner'
  },
  {
    id: 2,
    client: 'Prestige Legal Group',
    industry: 'Personal Injury',
    image: 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800&q=80',
    results: {
      revenue: '+523%',
      leads: '+1,856',
      conversion: '+45%',
      roi: '8.7X'
    },
    challenge: 'Low online visibility and poor lead quality.',
    solution: 'Precision targeting with multi-channel orchestration.',
    timeline: '4 months',
    investment: '$175K',
    testimonial: 'The sophistication of their AI targeting is unmatched. Game-changing results.',
    executive: 'Sarah Williams, CEO'
  },
  {
    id: 3,
    client: 'Manhattan Legal Elite',
    industry: 'Estate Planning',
    image: 'https://images.unsplash.com/photo-1497366811353-6870744d04b2?w=800&q=80',
    results: {
      revenue: '+692%',
      leads: '+3,120',
      conversion: '+72%',
      roi: '15.2X'
    },
    challenge: 'Outdated brand perception in competitive market.',
    solution: 'Luxury rebrand with AI-optimized campaign strategy.',
    timeline: '8 months',
    investment: '$500K',
    testimonial: 'They elevated our brand to match our expertise. Truly revolutionary.',
    executive: 'David Park, Senior Partner'
  }
]

export default function CaseStudies() {
  const [selectedStudy, setSelectedStudy] = useState(0)
  const [isHovered, setIsHovered] = useState(false)
  
  return (
    <div className="space-y-12">
      {/* Case Study Selector */}
      <div className="flex justify-center space-x-4">
        {caseStudies.map((study, index) => (
          <motion.button
            key={study.id}
            onClick={() => setSelectedStudy(index)}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className={`px-6 py-3 rounded-full border transition-all duration-300 ${
              selectedStudy === index
                ? 'bg-gradient-to-r from-gold-400 to-gold-600 text-black border-gold-400'
                : 'bg-white/5 text-white border-white/20 hover:bg-white/10'
            }`}
          >
            {study.client}
          </motion.button>
        ))}
      </div>
      
      {/* Case Study Display */}
      <AnimatePresence mode="wait">
        <motion.div
          key={selectedStudy}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          transition={{ duration: 0.5 }}
          className="grid grid-cols-1 lg:grid-cols-2 gap-12"
        >
          {/* Left: Image & Results */}
          <div className="space-y-6">
            <motion.div
              whileHover={{ scale: 1.02 }}
              className="relative overflow-hidden rounded-2xl"
              onMouseEnter={() => setIsHovered(true)}
              onMouseLeave={() => setIsHovered(false)}
            >
              <img 
                src={caseStudies[selectedStudy].image} 
                alt={caseStudies[selectedStudy].client}
                className="w-full h-96 object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent" />
              
              {/* Overlay Results */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: isHovered ? 1 : 0 }}
                className="absolute inset-0 bg-black/90 flex items-center justify-center"
              >
                <div className="grid grid-cols-2 gap-8">
                  {Object.entries(caseStudies[selectedStudy].results).map(([key, value]) => (
                    <div key={key} className="text-center">
                      <p className="text-4xl font-serif text-gold-400 mb-2">{value}</p>
                      <p className="text-white/70 capitalize">{key}</p>
                    </div>
                  ))}
                </div>
              </motion.div>
              
              {/* Client Badge */}
              <div className="absolute top-4 left-4">
                <div className="px-4 py-2 bg-black/50 backdrop-blur-xl border border-gold-400/30 rounded-full">
                  <p className="text-gold-400 text-sm font-medium">
                    {caseStudies[selectedStudy].industry}
                  </p>
                </div>
              </div>
            </motion.div>
            
            {/* Metrics Grid */}
            <div className="grid grid-cols-2 gap-4">
              <div className="p-6 bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl">
                <Calendar className="w-6 h-6 text-gold-400 mb-3" />
                <p className="text-2xl font-serif text-white mb-1">
                  {caseStudies[selectedStudy].timeline}
                </p>
                <p className="text-white/60 text-sm">Project Duration</p>
              </div>
              <div className="p-6 bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl">
                <DollarSign className="w-6 h-6 text-gold-400 mb-3" />
                <p className="text-2xl font-serif text-white mb-1">
                  {caseStudies[selectedStudy].investment}
                </p>
                <p className="text-white/60 text-sm">Total Investment</p>
              </div>
            </div>
          </div>
          
          {/* Right: Story */}
          <div className="space-y-8">
            <div>
              <h3 className="text-4xl font-serif text-white mb-4">
                {caseStudies[selectedStudy].client}
              </h3>
              <div className="w-24 h-1 bg-gradient-to-r from-gold-400 to-gold-600 rounded-full mb-8" />
            </div>
            
            <div className="space-y-6">
              <div>
                <h4 className="text-gold-400 font-medium mb-2">THE CHALLENGE</h4>
                <p className="text-white/80 text-lg leading-relaxed">
                  {caseStudies[selectedStudy].challenge}
                </p>
              </div>
              
              <div>
                <h4 className="text-gold-400 font-medium mb-2">THE SOLUTION</h4>
                <p className="text-white/80 text-lg leading-relaxed">
                  {caseStudies[selectedStudy].solution}
                </p>
              </div>
              
              <div className="p-8 bg-gradient-to-br from-gold-400/10 to-gold-600/10 border border-gold-400/20 rounded-2xl">
                <div className="flex items-start space-x-4">
                  <div className="flex-shrink-0">
                    <div className="w-2 h-2 bg-gold-400 rounded-full mt-2" />
                  </div>
                  <div className="space-y-3">
                    <p className="text-white text-lg italic leading-relaxed">
                      "{caseStudies[selectedStudy].testimonial}"
                    </p>
                    <p className="text-gold-400 font-medium">
                      — {caseStudies[selectedStudy].executive}
                    </p>
                  </div>
                </div>
              </div>
            </div>
            
            <motion.button
              whileHover={{ x: 10 }}
              className="flex items-center space-x-3 text-gold-400 hover:text-gold-300 transition-colors"
            >
              <span className="font-medium">View Full Case Study</span>
              <ChevronRight className="w-5 h-5" />
            </motion.button>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  )
}