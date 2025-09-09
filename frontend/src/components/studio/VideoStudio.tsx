'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Video, Upload, Sparkles, Play, Pause, Download, Settings, Palette, Music, Type, Layers, Film, Clock, Zap } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Slider } from '@/components/ui/slider'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

export default function VideoStudio() {
  const [videoDuration, setVideoDuration] = useState([30])
  const [isPlaying, setIsPlaying] = useState(false)
  const [selectedTemplate, setSelectedTemplate] = useState('luxury')
  const [brandAssets, setBrandAssets] = useState({
    logo: null,
    colors: ['#D4AF37', '#000000', '#FFF8E7'],
    font: 'Cormorant Garamond',
    tagline: 'Excellence in Legal Services'
  })

  const videoTemplates = [
    {
      id: 'luxury',
      name: 'Luxury Law',
      description: 'Sophisticated, minimalist design with gold accents',
      preview: '🎬',
      scenes: 5,
      music: 'Classical Piano'
    },
    {
      id: 'modern',
      name: 'Modern Professional',
      description: 'Clean, contemporary design with smooth transitions',
      preview: '🎥',
      scenes: 4,
      music: 'Corporate Ambient'
    },
    {
      id: 'bold',
      name: 'Bold Impact',
      description: 'Dynamic, high-energy design for maximum impact',
      preview: '📹',
      scenes: 6,
      music: 'Motivational'
    },
    {
      id: 'minimal',
      name: 'Minimalist Elite',
      description: 'Ultra-clean design focusing on typography',
      preview: '🎞️',
      scenes: 3,
      music: 'Soft Ambient'
    }
  ]

  const sceneTypes = [
    { id: 'intro', name: 'Brand Introduction', duration: 5 },
    { id: 'services', name: 'Services Showcase', duration: 10 },
    { id: 'testimonial', name: 'Client Testimonials', duration: 8 },
    { id: 'team', name: 'Team Presentation', duration: 7 },
    { id: 'cta', name: 'Call to Action', duration: 5 }
  ]

  return (
    <div className="min-h-screen bg-obsidian text-ivory">
      {/* Ambient Background */}
      <div className="fixed inset-0 bg-gradient-to-br from-obsidian via-charcoal to-obsidian pointer-events-none" />
      
      {/* Header */}
      <div className="relative border-b border-gold-300/20 backdrop-blur-sm bg-obsidian/50">
        <div className="container mx-auto px-6 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-gradient-to-br from-gold-400 to-gold-600 rounded-xl">
                <Film className="h-6 w-6 text-obsidian" />
              </div>
              <div>
                <h1 className="text-3xl font-serif text-ivory">Video Creation Studio</h1>
                <p className="text-gold-300 text-sm mt-1">Craft Cinematic Brand Stories • 30-60 Second Masterpieces</p>
              </div>
            </div>
            <Button className="bg-gradient-to-r from-gold-400 to-gold-600 text-obsidian hover:from-gold-500 hover:to-gold-700">
              <Zap className="h-4 w-4 mr-2" />
              Generate Video
            </Button>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Panel - Video Preview */}
          <div className="lg:col-span-2">
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm overflow-hidden">
              <div className="aspect-video bg-obsidian relative group">
                {/* Video Preview Area */}
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="text-center">
                    <div className="w-32 h-32 mx-auto mb-6 rounded-full bg-gradient-to-br from-gold-400 to-gold-600 flex items-center justify-center animate-pulse">
                      <Play className="h-16 w-16 text-obsidian ml-2" />
                    </div>
                    <h3 className="text-2xl font-serif text-ivory mb-2">Video Preview</h3>
                    <p className="text-gold-300">Your branded video will appear here</p>
                  </div>
                </div>
                
                {/* Playback Controls */}
                <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-obsidian to-transparent p-4">
                  <div className="flex items-center gap-4">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setIsPlaying(!isPlaying)}
                      className="text-ivory hover:text-gold-400"
                    >
                      {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5" />}
                    </Button>
                    <div className="flex-1 h-1 bg-charcoal rounded-full overflow-hidden">
                      <div className="h-full w-1/3 bg-gradient-to-r from-gold-400 to-gold-600" />
                    </div>
                    <span className="text-sm text-gold-300">0:{videoDuration[0]}</span>
                  </div>
                </div>
              </div>
              
              {/* Timeline */}
              <div className="p-6 border-t border-gold-300/20">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-serif text-ivory">Timeline</h3>
                  <div className="flex items-center gap-2 text-sm text-gold-300">
                    <Clock className="h-4 w-4" />
                    {videoDuration[0]} seconds
                  </div>
                </div>
                
                {/* Scene Timeline */}
                <div className="space-y-2">
                  {sceneTypes.slice(0, 3).map((scene, index) => (
                    <motion.div
                      key={scene.id}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.1 }}
                      className="flex items-center gap-3 p-3 bg-obsidian/50 rounded-lg border border-gold-300/10 hover:border-gold-300/30 transition-colors cursor-pointer"
                    >
                      <div className="w-16 h-10 bg-gradient-to-br from-charcoal to-obsidian rounded border border-gold-300/20" />
                      <div className="flex-1">
                        <p className="text-sm font-medium text-ivory">{scene.name}</p>
                        <p className="text-xs text-gold-300/70">{scene.duration}s</p>
                      </div>
                      <Layers className="h-4 w-4 text-gold-300/50" />
                    </motion.div>
                  ))}
                </div>
              </div>
            </Card>
          </div>

          {/* Right Panel - Controls */}
          <div className="space-y-6">
            {/* Duration Control */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <Label className="text-ivory font-serif">Video Duration</Label>
                  <span className="text-gold-400 font-medium">{videoDuration[0]}s</span>
                </div>
                <Slider
                  value={videoDuration}
                  onValueChange={setVideoDuration}
                  min={30}
                  max={60}
                  step={5}
                  className="[&_[role=slider]]:bg-gradient-to-r [&_[role=slider]]:from-gold-400 [&_[role=slider]]:to-gold-600"
                />
                <div className="flex justify-between text-xs text-gold-300/70">
                  <span>30s</span>
                  <span>45s</span>
                  <span>60s</span>
                </div>
              </div>
            </Card>

            {/* Template Selection */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">Video Template</Label>
              <div className="space-y-3">
                {videoTemplates.map((template) => (
                  <motion.button
                    key={template.id}
                    onClick={() => setSelectedTemplate(template.id)}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className={`w-full p-4 rounded-lg border transition-all text-left ${
                      selectedTemplate === template.id
                        ? 'bg-gradient-to-r from-gold-400/20 to-gold-600/20 border-gold-400'
                        : 'bg-obsidian/50 border-gold-300/20 hover:border-gold-300/40'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <span className="text-2xl">{template.preview}</span>
                      <div className="flex-1">
                        <h4 className="font-medium text-ivory">{template.name}</h4>
                        <p className="text-xs text-gold-300/70 mt-1">{template.description}</p>
                        <div className="flex items-center gap-4 mt-2 text-xs text-gold-300/50">
                          <span>{template.scenes} scenes</span>
                          <span>•</span>
                          <span>{template.music}</span>
                        </div>
                      </div>
                    </div>
                  </motion.button>
                ))}
              </div>
            </Card>

            {/* Brand Assets */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">Brand Assets</Label>
              <div className="space-y-4">
                <Button variant="outline" className="w-full border-gold-300/30 text-ivory hover:bg-gold-400/10">
                  <Upload className="h-4 w-4 mr-2" />
                  Upload Logo
                </Button>
                
                <div>
                  <Label className="text-sm text-gold-300 mb-2 block">Brand Colors</Label>
                  <div className="flex gap-2">
                    {brandAssets.colors.map((color, index) => (
                      <div
                        key={index}
                        className="w-10 h-10 rounded border border-gold-300/30"
                        style={{ backgroundColor: color }}
                      />
                    ))}
                  </div>
                </div>
                
                <div>
                  <Label className="text-sm text-gold-300 mb-2 block">Font Style</Label>
                  <Select defaultValue={brandAssets.font}>
                    <SelectTrigger className="bg-obsidian/50 border-gold-300/30 text-ivory">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-charcoal border-gold-300/30">
                      <SelectItem value="Cormorant Garamond">Cormorant Garamond</SelectItem>
                      <SelectItem value="Manrope">Manrope</SelectItem>
                      <SelectItem value="Playfair Display">Playfair Display</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </Card>

            {/* Action Buttons */}
            <div className="space-y-3">
              <Button className="w-full bg-gradient-to-r from-gold-400 to-gold-600 text-obsidian hover:from-gold-500 hover:to-gold-700">
                <Sparkles className="h-4 w-4 mr-2" />
                Generate Video with AI
              </Button>
              <Button variant="outline" className="w-full border-gold-300/30 text-ivory hover:bg-gold-400/10">
                <Download className="h-4 w-4 mr-2" />
                Export Video
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}