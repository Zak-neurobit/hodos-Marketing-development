'use client'

import { useState, useCallback, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  Image, Wand2, Palette, Type, Layers, Download, Upload, 
  Sparkles, Crop, Sliders, Eye, EyeOff, Undo, Redo,
  ZoomIn, ZoomOut, Move, Square, Circle, Pen
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Slider } from '@/components/ui/slider'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'

interface ImageLayer {
  id: string
  type: 'image' | 'text' | 'shape' | 'effect'
  content: any
  position: { x: number; y: number }
  size: { width: number; height: number }
  opacity: number
  visible: boolean
  locked: boolean
}

export default function NanoBananaIntegration() {
  const [selectedImage, setSelectedImage] = useState<string | null>(null)
  const [layers, setLayers] = useState<ImageLayer[]>([])
  const [selectedLayer, setSelectedLayer] = useState<string | null>(null)
  const [zoom, setZoom] = useState(100)
  const [brightness, setBrightness] = useState([100])
  const [contrast, setContrast] = useState([100])
  const [saturation, setSaturation] = useState([100])
  const [activeTab, setActiveTab] = useState('edit')
  const canvasRef = useRef<HTMLCanvasElement>(null)

  // AI-powered editing tools
  const aiTools = [
    { id: 'remove-bg', name: 'Remove Background', icon: Wand2, description: 'AI background removal' },
    { id: 'enhance', name: 'Enhance Quality', icon: Sparkles, description: 'AI image enhancement' },
    { id: 'style-transfer', name: 'Style Transfer', icon: Palette, description: 'Apply artistic styles' },
    { id: 'smart-crop', name: 'Smart Crop', icon: Crop, description: 'AI-powered cropping' },
  ]

  // Campaign templates
  const campaignTemplates = [
    { id: 'google-ads', name: 'Google Ads', sizes: ['1200x628', '300x250', '728x90'] },
    { id: 'facebook', name: 'Facebook', sizes: ['1200x630', '1080x1080'] },
    { id: 'instagram', name: 'Instagram', sizes: ['1080x1080', '1080x1920'] },
    { id: 'linkedin', name: 'LinkedIn', sizes: ['1200x627', '1200x1200'] },
    { id: 'tiktok', name: 'TikTok', sizes: ['1080x1920', '720x1280'] },
  ]

  const handleImageUpload = useCallback((event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      const reader = new FileReader()
      reader.onload = (e) => {
        const imageUrl = e.target?.result as string
        setSelectedImage(imageUrl)
        
        // Add as new layer
        const newLayer: ImageLayer = {
          id: `layer-${Date.now()}`,
          type: 'image',
          content: imageUrl,
          position: { x: 0, y: 0 },
          size: { width: 100, height: 100 },
          opacity: 100,
          visible: true,
          locked: false
        }
        setLayers([...layers, newLayer])
        setSelectedLayer(newLayer.id)
      }
      reader.readAsDataURL(file)
    }
  }, [layers])

  const applyAITool = (toolId: string) => {
    // Placeholder for AI tool integration
    console.log(`Applying AI tool: ${toolId}`)
    // This would connect to Nano Banana API
  }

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
                <Image className="h-6 w-6 text-obsidian" />
              </div>
              <div>
                <h1 className="text-3xl font-serif text-ivory">Visual Content Studio</h1>
                <p className="text-gold-300 text-sm mt-1">AI-Powered Image Editing • Nano Banana Integration</p>
              </div>
            </div>
            <div className="flex gap-3">
              <Button variant="outline" className="border-gold-300/30 text-ivory hover:bg-gold-400/10">
                <Undo className="h-4 w-4 mr-2" />
                Undo
              </Button>
              <Button variant="outline" className="border-gold-300/30 text-ivory hover:bg-gold-400/10">
                <Redo className="h-4 w-4 mr-2" />
                Redo
              </Button>
              <Button className="bg-gradient-to-r from-gold-400 to-gold-600 text-obsidian hover:from-gold-500 hover:to-gold-700">
                <Download className="h-4 w-4 mr-2" />
                Export
              </Button>
            </div>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
          {/* Left Sidebar - Tools */}
          <div className="space-y-6">
            {/* Upload */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">Upload Image</Label>
              <label className="block">
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleImageUpload}
                  className="hidden"
                />
                <Button
                  variant="outline"
                  className="w-full border-gold-300/30 text-ivory hover:bg-gold-400/10"
                  asChild
                >
                  <span>
                    <Upload className="h-4 w-4 mr-2" />
                    Choose Image
                  </span>
                </Button>
              </label>
            </Card>

            {/* AI Tools */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">AI Tools</Label>
              <div className="space-y-2">
                {aiTools.map((tool) => (
                  <motion.button
                    key={tool.id}
                    onClick={() => applyAITool(tool.id)}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className="w-full p-3 rounded-lg bg-obsidian/50 border border-gold-300/20 hover:border-gold-300/40 transition-all text-left"
                  >
                    <div className="flex items-center gap-3">
                      <tool.icon className="h-4 w-4 text-gold-400" />
                      <div className="flex-1">
                        <p className="text-sm font-medium text-ivory">{tool.name}</p>
                        <p className="text-xs text-gold-300/50">{tool.description}</p>
                      </div>
                    </div>
                  </motion.button>
                ))}
              </div>
            </Card>

            {/* Adjustments */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">Adjustments</Label>
              <div className="space-y-4">
                <div>
                  <div className="flex justify-between mb-2">
                    <Label className="text-sm text-gold-300">Brightness</Label>
                    <span className="text-xs text-gold-400">{brightness[0]}%</span>
                  </div>
                  <Slider
                    value={brightness}
                    onValueChange={setBrightness}
                    min={0}
                    max={200}
                    className="[&_[role=slider]]:bg-gradient-to-r [&_[role=slider]]:from-gold-400 [&_[role=slider]]:to-gold-600"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-2">
                    <Label className="text-sm text-gold-300">Contrast</Label>
                    <span className="text-xs text-gold-400">{contrast[0]}%</span>
                  </div>
                  <Slider
                    value={contrast}
                    onValueChange={setContrast}
                    min={0}
                    max={200}
                    className="[&_[role=slider]]:bg-gradient-to-r [&_[role=slider]]:from-gold-400 [&_[role=slider]]:to-gold-600"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-2">
                    <Label className="text-sm text-gold-300">Saturation</Label>
                    <span className="text-xs text-gold-400">{saturation[0]}%</span>
                  </div>
                  <Slider
                    value={saturation}
                    onValueChange={setSaturation}
                    min={0}
                    max={200}
                    className="[&_[role=slider]]:bg-gradient-to-r [&_[role=slider]]:from-gold-400 [&_[role=slider]]:to-gold-600"
                  />
                </div>
              </div>
            </Card>
          </div>

          {/* Center - Canvas */}
          <div className="lg:col-span-2">
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm overflow-hidden h-full">
              {/* Toolbar */}
              <div className="border-b border-gold-300/20 bg-obsidian/50 p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Button size="sm" variant="ghost" className="text-ivory hover:text-gold-400">
                      <Move className="h-4 w-4" />
                    </Button>
                    <Button size="sm" variant="ghost" className="text-ivory hover:text-gold-400">
                      <Square className="h-4 w-4" />
                    </Button>
                    <Button size="sm" variant="ghost" className="text-ivory hover:text-gold-400">
                      <Circle className="h-4 w-4" />
                    </Button>
                    <Button size="sm" variant="ghost" className="text-ivory hover:text-gold-400">
                      <Pen className="h-4 w-4" />
                    </Button>
                    <Button size="sm" variant="ghost" className="text-ivory hover:text-gold-400">
                      <Type className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setZoom(Math.max(25, zoom - 25))}
                      className="text-ivory hover:text-gold-400"
                    >
                      <ZoomOut className="h-4 w-4" />
                    </Button>
                    <span className="text-sm text-gold-300 min-w-[3rem] text-center">{zoom}%</span>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setZoom(Math.min(200, zoom + 25))}
                      className="text-ivory hover:text-gold-400"
                    >
                      <ZoomIn className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>
              
              {/* Canvas Area */}
              <div className="relative h-[600px] bg-obsidian/30 flex items-center justify-center overflow-hidden">
                {selectedImage ? (
                  <div 
                    className="relative"
                    style={{ 
                      transform: `scale(${zoom / 100})`,
                      filter: `brightness(${brightness[0]}%) contrast(${contrast[0]}%) saturate(${saturation[0]}%)`,
                      transition: 'transform 0.2s'
                    }}
                  >
                    <img 
                      src={selectedImage} 
                      alt="Editing canvas" 
                      className="max-w-full max-h-[500px] rounded-lg shadow-2xl"
                    />
                  </div>
                ) : (
                  <div className="text-center">
                    <div className="w-32 h-32 mx-auto mb-6 rounded-full bg-gradient-to-br from-gold-400/20 to-gold-600/20 flex items-center justify-center">
                      <Image className="h-16 w-16 text-gold-400" />
                    </div>
                    <h3 className="text-xl font-serif text-ivory mb-2">No Image Selected</h3>
                    <p className="text-gold-300/70">Upload an image to start editing</p>
                  </div>
                )}
              </div>
            </Card>
          </div>

          {/* Right Sidebar - Layers & Export */}
          <div className="space-y-6">
            {/* Layers */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <div className="flex items-center justify-between mb-4">
                <Label className="text-ivory font-serif">Layers</Label>
                <Button size="sm" variant="ghost" className="text-gold-400">
                  <Layers className="h-4 w-4" />
                </Button>
              </div>
              <div className="space-y-2">
                {layers.map((layer, index) => (
                  <motion.div
                    key={layer.id}
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`p-3 rounded-lg border transition-all cursor-pointer ${
                      selectedLayer === layer.id
                        ? 'bg-gold-400/10 border-gold-400'
                        : 'bg-obsidian/50 border-gold-300/20 hover:border-gold-300/40'
                    }`}
                    onClick={() => setSelectedLayer(layer.id)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        {layer.visible ? (
                          <Eye className="h-3 w-3 text-gold-400" />
                        ) : (
                          <EyeOff className="h-3 w-3 text-gold-300/30" />
                        )}
                        <span className="text-sm text-ivory">Layer {index + 1}</span>
                      </div>
                      <span className="text-xs text-gold-300/50">{layer.type}</span>
                    </div>
                  </motion.div>
                ))}
              </div>
            </Card>

            {/* Campaign Templates */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">Export for Campaign</Label>
              <Tabs defaultValue="google-ads" className="w-full">
                <TabsList className="grid grid-cols-2 gap-1 bg-obsidian/50">
                  <TabsTrigger value="google-ads" className="data-[state=active]:bg-gold-400/20">Google</TabsTrigger>
                  <TabsTrigger value="facebook" className="data-[state=active]:bg-gold-400/20">Meta</TabsTrigger>
                </TabsList>
                {campaignTemplates.slice(0, 2).map((template) => (
                  <TabsContent key={template.id} value={template.id} className="space-y-2 mt-4">
                    {template.sizes.map((size) => (
                      <Button
                        key={size}
                        variant="outline"
                        className="w-full justify-between border-gold-300/30 text-ivory hover:bg-gold-400/10"
                      >
                        <span className="text-sm">{size}</span>
                        <Download className="h-3 w-3" />
                      </Button>
                    ))}
                  </TabsContent>
                ))}
              </Tabs>
            </Card>

            {/* Export Options */}
            <Card className="bg-charcoal/50 border-gold-300/20 backdrop-blur-sm p-6">
              <Label className="text-ivory font-serif block mb-4">Quick Export</Label>
              <div className="space-y-3">
                <Button className="w-full bg-gradient-to-r from-gold-400 to-gold-600 text-obsidian hover:from-gold-500 hover:to-gold-700">
                  <Sparkles className="h-4 w-4 mr-2" />
                  Export All Sizes
                </Button>
                <Button variant="outline" className="w-full border-gold-300/30 text-ivory hover:bg-gold-400/10">
                  <Download className="h-4 w-4 mr-2" />
                  Download Original
                </Button>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}