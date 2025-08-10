#!/usr/bin/env python3
"""
Demo of Business Profile & Branding System
Helping businesses define their identity, values, and brand
"""

import json
from datetime import datetime

print("\n🏢 HODOS BUSINESS PROFILE & BRANDING")
print("=" * 70)
print("Define Your Business Identity & Create a Powerful Brand\n")

print("🎯 BUSINESS PROFILING WIZARD")
print("=" * 50)

print("\n👋 Welcome! Let's help you build a strong business identity.")
print("   We'll guide you through defining your mission, vision, values,")
print("   and creating a compelling brand that resonates with clients.\n")

print("📊 Profile Completion: 15% → Let's fix that!\n")

print("\n\n📋 STEP 1: BUSINESS BASICS")
print("=" * 50)

print("\n🏢 Tell us about your business:\n")

business_info = {
    "name": "Smith & Associates Law Firm",
    "industry": "Law Firm",
    "sub_industry": "Personal Injury",
    "years_in_business": 12,
    "team_size": "11-50 employees",
    "location": "Los Angeles, CA"
}

for key, value in business_info.items():
    print(f"   {key.replace('_', ' ').title()}: {value}")

print("\n🎯 Industry-Specific Template Applied!")
print("   ✅ Pre-filled content based on successful law firms")
print("   ✅ Customized for personal injury practice")
print("   ✅ Local market considerations included")

print("\n\n📝 STEP 2: MISSION STATEMENT")
print("=" * 50)

print("\n🤖 AI-Generated Mission Statement Options:\n")

missions = [
    "To provide compassionate and aggressive legal representation to injury victims, ensuring they receive the justice and compensation they deserve while treating each client with dignity and respect.",
    "We fight tirelessly for the rights of injured individuals and their families, combining legal excellence with genuine care to achieve maximum compensation and peace of mind.",
    "Our mission is to be the voice for those who have been wronged, delivering exceptional legal services with integrity, dedication, and an unwavering commitment to justice."
]

for i, mission in enumerate(missions, 1):
    print(f"{i}. {mission}\n")

print("💡 Tip: Choose a mission that reflects your core purpose and values")

print("\n\n🔭 STEP 3: VISION STATEMENT")
print("=" * 50)

print("\n🤖 AI-Generated Vision Statement Options:\n")

visions = [
    "To be Los Angeles' most trusted personal injury law firm, known for transforming lives through exceptional legal advocacy and setting the standard for client care.",
    "To create a future where every injury victim has access to justice, becoming the firm that insurance companies fear and clients recommend without hesitation.",
    "To build the premier personal injury practice in Southern California, recognized for record-setting results and unwavering dedication to our community."
]

for i, vision in enumerate(visions, 1):
    print(f"{i}. {vision}\n")

print("💡 Tip: Your vision should inspire and show where you're headed")

print("\n\n💎 STEP 4: CORE VALUES")
print("=" * 50)

print("\n🤖 AI-Generated Core Values:\n")

values = [
    {"value": "Compassion", "description": "We treat every client with empathy, understanding their pain and fighting for their future."},
    {"value": "Excellence", "description": "We pursue the highest standards of legal practice and never settle for less than our clients deserve."},
    {"value": "Integrity", "description": "We maintain absolute honesty and transparency in all our dealings."},
    {"value": "Justice", "description": "We believe everyone deserves fair treatment and work tirelessly to right wrongs."},
    {"value": "Results", "description": "We measure success by the positive impact we make on our clients' lives."}
]

for val in values:
    print(f"✨ {val['value']}")
    print(f"   {val['description']}\n")

print("\n\n🎯 STEP 5: UNIQUE VALUE PROPOSITION")
print("=" * 50)

print("\n🤖 AI-Generated Value Propositions:\n")

uvps = [
    "We combine 30+ years of experience with cutting-edge technology and genuine compassion to secure maximum compensation faster than traditional firms, with no fees unless we win.",
    "Los Angeles' only personal injury firm with a 98% success rate, in-house medical experts, and a track record of $500M+ in settlements—all while treating you like family.",
    "We turn David vs. Goliath battles into victories, leveraging our former insurance defense experience and aggressive litigation approach to get you 3x more than average settlements."
]

for i, uvp in enumerate(uvps, 1):
    print(f"{i}. {uvp}\n")

print("\n\n🎨 STEP 6: BRAND IDENTITY")
print("=" * 50)

print("\n🏷️ Brand Name: Smith & Associates")
print("📝 Tagline Options:")

taglines = [
    "Justice. Results. Peace of Mind.",
    "Your Recovery is Our Mission",
    "Fighting for You. Winning for You.",
    "Maximum Recovery. Minimum Stress.",
    "Where Injured Clients Become Success Stories"
]

for tagline in taglines:
    print(f"   • {tagline}")

print("\n\n🎨 Brand Personality:")
personality = ["Professional", "Compassionate", "Trustworthy", "Aggressive (in court)", "Accessible"]
print("   " + " | ".join(personality))

print("\n🗣️ Tone of Voice: Professional yet approachable, confident but not arrogant")

print("\n\n🎨 STEP 7: VISUAL IDENTITY")
print("=" * 50)

print("\n🎨 Recommended Color Palettes:\n")

palettes = [
    {
        "name": "Trust & Authority",
        "colors": {
            "Primary": "#1a365d (Navy Blue)",
            "Secondary": "#2c5282 (Royal Blue)",
            "Accent": "#d69e2e (Gold)",
            "Neutral": "#f7fafc (Light Gray)"
        },
        "psychology": "Conveys trust, professionalism, and success"
    },
    {
        "name": "Modern Professional",
        "colors": {
            "Primary": "#2d3748 (Charcoal)",
            "Secondary": "#e53e3e (Bold Red)",
            "Accent": "#3182ce (Bright Blue)",
            "Neutral": "#ffffff (White)"
        },
        "psychology": "Shows strength, urgency, and modernity"
    },
    {
        "name": "Approachable Expert",
        "colors": {
            "Primary": "#2b6cb5 (Friendly Blue)",
            "Secondary": "#48bb78 (Success Green)",
            "Accent": "#ed8936 (Warm Orange)",
            "Neutral": "#f0f4f8 (Soft Gray)"
        },
        "psychology": "Feels accessible, positive, and helpful"
    }
]

for palette in palettes:
    print(f"🎨 {palette['name']}")
    for role, color in palette['colors'].items():
        print(f"   {role}: {color}")
    print(f"   Psychology: {palette['psychology']}\n")

print("\n🔤 Recommended Font Combinations:\n")

fonts = [
    {
        "name": "Classic Authority",
        "primary": "Playfair Display (Serif)",
        "secondary": "Open Sans (Sans-serif)",
        "use": "Traditional, trustworthy feel"
    },
    {
        "name": "Modern Professional",
        "primary": "Montserrat (Sans-serif)",
        "secondary": "Lato (Sans-serif)",
        "use": "Clean, contemporary appearance"
    }
]

for font in fonts:
    print(f"📝 {font['name']}")
    print(f"   Headlines: {font['primary']}")
    print(f"   Body Text: {font['secondary']}")
    print(f"   Best for: {font['use']}\n")

print("\n\n🎯 STEP 8: SERVICE OFFERINGS")
print("=" * 50)

print("\n📋 Primary Services:\n")

services = [
    {
        "name": "Personal Injury Claims",
        "description": "Comprehensive representation for all accident victims",
        "features": ["Free consultation", "No win, no fee", "24/7 availability"],
        "pricing": "33% contingency fee"
    },
    {
        "name": "Car Accident Cases",
        "description": "Specialized expertise in motor vehicle accidents",
        "features": ["Accident reconstruction", "Medical expert network", "Insurance negotiation"],
        "pricing": "33% contingency fee"
    },
    {
        "name": "Workplace Injuries",
        "description": "Workers' compensation and third-party claims",
        "features": ["OSHA violation investigation", "Disability benefits", "Vocational rehabilitation"],
        "pricing": "20% for WC, 33% for third-party"
    }
]

for service in services:
    print(f"⚖️ {service['name']}")
    print(f"   {service['description']}")
    print(f"   Key Features: {', '.join(service['features'])}")
    print(f"   Pricing: {service['pricing']}\n")

print("\n\n👥 STEP 9: CLIENT PERSONAS")
print("=" * 50)

print("\n🤖 AI-Generated Client Personas:\n")

personas = [
    {
        "name": "The Injured Worker (40% of clients)",
        "profile": "Blue-collar professional injured on the job",
        "demographics": "Age 35-55, Income $40-70k, Male/Female",
        "goals": ["Get medical bills paid", "Return to work", "Support family"],
        "challenges": ["Employer pressure", "Complex paperwork", "Financial stress"],
        "decision_factors": ["Spanish speaking staff", "Free consultation", "Track record with work injuries"]
    },
    {
        "name": "The Accident Victim (35% of clients)",
        "profile": "Individual injured in car/motorcycle accident",
        "demographics": "Age 25-45, Income $30-80k, Diverse",
        "goals": ["Full recovery", "Fair compensation", "Hold at-fault party accountable"],
        "challenges": ["Insurance companies", "Medical appointments", "Vehicle replacement"],
        "decision_factors": ["Contingency fee", "Reviews/testimonials", "Quick response time"]
    },
    {
        "name": "The Family Protector (25% of clients)",
        "profile": "Seeking justice for injured family member",
        "demographics": "Age 40-65, Income $50-100k, Primary caregiver",
        "goals": ["Best care for loved one", "Financial security", "Accountability"],
        "challenges": ["Emotional trauma", "Time constraints", "Medical decisions"],
        "decision_factors": ["Compassion", "Communication", "Experience with serious injuries"]
    }
]

for persona in personas:
    print(f"👤 {persona['name']}")
    print(f"   Profile: {persona['profile']}")
    print(f"   Demographics: {persona['demographics']}")
    print(f"   Goals: {', '.join(persona['goals'])}")
    print(f"   Pain Points: {', '.join(persona['challenges'])}")
    print(f"   What Matters: {', '.join(persona['decision_factors'])}\n")

print("\n\n📊 STEP 10: PROFILE COMPLETION")
print("=" * 50)

print("\n✅ Congratulations! Your Business Profile is now 100% complete!\n")

print("📊 What we've accomplished:")
checklist = [
    "✅ Defined your business identity",
    "✅ Created mission & vision statements",
    "✅ Established core values",
    "✅ Developed unique value proposition",
    "✅ Built brand identity & voice",
    "✅ Selected visual identity",
    "✅ Documented service offerings",
    "✅ Identified target personas"
]

for item in checklist:
    print(f"   {item}")

print("\n\n🎯 BRAND SUMMARY")
print("=" * 50)

print(f"""
Business: Smith & Associates Law Firm
Industry: Personal Injury Law
Location: Los Angeles, CA

Mission: {missions[1][:100]}...

Vision: {visions[0][:100]}...

Core Values: {', '.join([v['value'] for v in values[:3]])}

UVP: {uvps[1][:100]}...

Brand Voice: Professional, Compassionate, Results-Driven
Primary Color: #1a365d (Navy Blue)
Tagline: "Your Recovery is Our Mission"

Target Market: Injured workers, accident victims, and their families in LA
""")

print("\n\n🚀 NEXT STEPS")
print("=" * 50)

print("\n📋 Your personalized action plan:\n")

next_steps = [
    {
        "priority": "High",
        "action": "Update website with new brand identity",
        "impact": "Immediate brand consistency",
        "time": "1 week"
    },
    {
        "priority": "High",
        "action": "Create SEO-optimized content using personas",
        "impact": "Better targeting & conversion",
        "time": "2 weeks"
    },
    {
        "priority": "Medium",
        "action": "Launch targeted PPC campaigns",
        "impact": "Qualified lead generation",
        "time": "3 days"
    },
    {
        "priority": "Medium",
        "action": "Develop brand guidelines document",
        "impact": "Consistent marketing",
        "time": "1 week"
    }
]

print("Priority  Action                                Impact                   Timeline")
print("-" * 80)
for step in next_steps:
    print(f"{step['priority']:<9} {step['action']:<37} {step['impact']:<24} {step['time']}")

print("\n\n💻 API INTEGRATION")
print("=" * 50)

print("\n# Get your complete profile")
print("curl -X GET https://api.hodos.ai/business-profile/profile \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN'")

print("\n# Generate mission statement")
print("curl -X POST https://api.hodos.ai/business-profile/generate/mission \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print('    "business_name": "Your Law Firm",')
print('    "industry": "law_firm",')
print('    "services": ["personal injury", "car accidents"],')
print('    "values": ["integrity", "justice", "compassion"],')
print('    "target_audience": "injury victims"')
print("  }'")

print("\n# Get brand color suggestions")
print("curl -X GET https://api.hodos.ai/business-profile/brand/colors \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print('    "industry": "law_firm",')
print('    "brand_personality": ["professional", "trustworthy", "approachable"]')
print("  }'")

print("\n🏆 Your Business Identity is Now Crystal Clear - Time to Dominate!\n")