'use client'

import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Quote, Star, Award, ChevronLeft, ChevronRight } from 'lucide-react'

const testimonials = [
  {
    id: 1,
    name: 'Alexander Sterling',
    title: 'Managing Partner',
    firm: 'Sterling & Associates',
    image: 'https://images.unsplash.com/photo-1560250097-0b93528c311a?w=400&q=80',
    quote: 'HODOS has completely transformed how we approach marketing. Their AI-powered platform delivered a 12x ROI in just 6 months. This isn\'t just marketing—it\'s strategic dominance.',
    rating: 5,
    revenue: '+$4.2M',
    period: '6 months'
  },
  {
    id: 2,
    name: 'Victoria Chen',
    title: 'CEO & Founder',
    firm: 'Chen Legal Group',
    image: 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=400&q=80',
    quote: 'The sophistication of HODOS\'s platform is unmatched. We\'ve seen 847% growth in qualified leads. Every law firm serious about growth needs this.',
    rating: 5,
    revenue: '+$6.8M',
    period: '8 months'
  },
  {
    id: 3,
    name: 'Marcus Rodriguez',
    title: 'Senior Partner',
    firm: 'Rodriguez & Partners LLP',
    image: 'https://images.unsplash.com/photo-1556157382-97eda2d62296?w=400&q=80',
    quote: 'Working with HODOS feels like having a Fortune 500 marketing department. The results are extraordinary—our firm has never grown this fast.',
    rating: 5,
    revenue: '+$3.1M',
    period: '4 months'
  },
  {
    id: 4,
    name: 'Diana Whitmore',
    title: 'Executive Director',
    firm: 'Whitmore Legal Advisors',
    image: 'https://images.unsplash.com/photo-1551836022-deb4988cc6c0?w=400&q=80',
    quote: 'HODOS elevated our brand to match our expertise. The platform\'s intelligence is revolutionary. We\'re now the fastest-growing firm in our market.',
    rating: 5,
    revenue: '+$5.5M',
    period: '7 months'
  }
]

export default function ExecutiveTestimonials() {
  const [currentIndex, setCurrentIndex] = useState(0)
  const [isAutoPlaying, setIsAutoPlaying] = useState(true)
  
  useEffect(() => {
    if (!isAutoPlaying) return
    
    const timer = setInterval(() => {
      setCurrentIndex((prev) => (prev + 1) % testimonials.length)
    }, 5000)
    
    return () => clearInterval(timer)
  }, [isAutoPlaying])
  
  const handlePrevious = () => {
    setIsAutoPlaying(false)
    setCurrentIndex((prev) => (prev - 1 + testimonials.length) % testimonials.length)
  }
  
  const handleNext = () => {
    setIsAutoPlaying(false)
    setCurrentIndex((prev) => (prev + 1) % testimonials.length)
  }
  
  return (
    <div className="relative">
      {/* Main Testimonial Display */}
      <AnimatePresence mode="wait">
        <motion.div
          key={currentIndex}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
          transition={{ duration: 0.5 }}
          className="max-w-5xl mx-auto"
        >
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-12 items-center">
            {/* Executive Profile */}
            <div className="lg:col-span-1">
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                transition={{ delay: 0.2 }}
                className="relative"
              >
                <div className="absolute inset-0 bg-gradient-to-br from-gold-400 to-gold-600 rounded-2xl blur-2xl opacity-20" />
                <div className="relative bg-black/50 backdrop-blur-xl border border-gold-400/30 rounded-2xl p-8 text-center">
                  <div className="relative w-32 h-32 mx-auto mb-6">
                    <img
                      src={testimonials[currentIndex].image}
                      alt={testimonials[currentIndex].name}
                      className="w-full h-full rounded-full object-cover border-4 border-gold-400/30"
                    />
                    <div className="absolute -bottom-2 -right-2 w-10 h-10 bg-gradient-to-br from-gold-400 to-gold-600 rounded-full flex items-center justify-center">
                      <Award className="w-5 h-5 text-black" />
                    </div>
                  </div>
                  
                  <h3 className="text-xl font-serif text-white mb-1">
                    {testimonials[currentIndex].name}
                  </h3>
                  <p className="text-gold-400 text-sm mb-1">
                    {testimonials[currentIndex].title}
                  </p>
                  <p className="text-white/60 text-sm mb-4">
                    {testimonials[currentIndex].firm}
                  </p>
                  
                  {/* Rating Stars */}
                  <div className="flex justify-center space-x-1 mb-4">
                    {[...Array(5)].map((_, i) => (
                      <Star key={i} className="w-4 h-4 text-gold-400 fill-current" />
                    ))}
                  </div>
                  
                  {/* Results */}
                  <div className="grid grid-cols-2 gap-4 pt-4 border-t border-white/10">
                    <div>
                      <p className="text-2xl font-serif text-gold-400">
                        {testimonials[currentIndex].revenue}
                      </p>
                      <p className="text-xs text-white/60">Revenue Growth</p>
                    </div>
                    <div>
                      <p className="text-2xl font-serif text-gold-400">
                        {testimonials[currentIndex].period}
                      </p>
                      <p className="text-xs text-white/60">Time Frame</p>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>
            
            {/* Testimonial Quote */}
            <div className="lg:col-span-2">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="relative"
              >
                <Quote className="absolute -top-4 -left-4 w-12 h-12 text-gold-400/20" />
                <Quote className="absolute -bottom-4 -right-4 w-12 h-12 text-gold-400/20 rotate-180" />
                
                <div className="p-12">
                  <p className="text-2xl md:text-3xl font-serif text-white leading-relaxed italic">
                    {testimonials[currentIndex].quote}
                  </p>
                </div>
              </motion.div>
            </div>
          </div>
        </motion.div>
      </AnimatePresence>
      
      {/* Navigation Controls */}
      <div className="flex items-center justify-center mt-12 space-x-6">
        <button
          onClick={handlePrevious}
          className="p-3 rounded-full border border-white/20 hover:bg-white/10 transition-all duration-300"
        >
          <ChevronLeft className="w-5 h-5 text-white" />
        </button>
        
        {/* Progress Indicators */}
        <div className="flex space-x-3">
          {testimonials.map((_, index) => (
            <button
              key={index}
              onClick={() => {
                setIsAutoPlaying(false)
                setCurrentIndex(index)
              }}
              className={`transition-all duration-300 ${
                index === currentIndex
                  ? 'w-12 h-2 bg-gradient-to-r from-gold-400 to-gold-600 rounded-full'
                  : 'w-2 h-2 bg-white/30 rounded-full hover:bg-white/50'
              }`}
            />
          ))}
        </div>
        
        <button
          onClick={handleNext}
          className="p-3 rounded-full border border-white/20 hover:bg-white/10 transition-all duration-300"
        >
          <ChevronRight className="w-5 h-5 text-white" />
        </button>
      </div>
      
      {/* Trust Badges */}
      <div className="mt-16 flex flex-wrap justify-center gap-8">
        {[
          { label: '500+', sublabel: 'Law Firms Transformed' },
          { label: '$2.3B+', sublabel: 'Revenue Generated' },
          { label: '99.7%', sublabel: 'Client Retention' },
          { label: '847%', sublabel: 'Average ROI' }
        ].map((badge, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 + index * 0.1 }}
            className="text-center"
          >
            <p className="text-3xl font-serif text-gold-400 mb-1">{badge.label}</p>
            <p className="text-sm text-white/60">{badge.sublabel}</p>
          </motion.div>
        ))}
      </div>
    </div>
  )
}