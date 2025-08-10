#!/usr/bin/env python3
"""
Demo of 360° SEO Sales Machine
Complete search engine optimization platform
"""

import json
from datetime import datetime, timedelta

print("\n🔍 HODOS SEO 360° SALES MACHINE")
print("=" * 70)
print("Complete SEO Platform for Law Firms & Professional Services\n")

print("🎯 INDUSTRY SPECIALIZATION")
print("=" * 50)

industries = {
    "Law Firms": {
        "keywords": ["personal injury lawyer", "divorce attorney", "criminal defense", "immigration lawyer"],
        "content_focus": ["Case results", "Client testimonials", "Practice areas", "Attorney profiles"],
        "local_seo": True,
        "avg_case_value": "$5,000 - $50,000"
    },
    "Medical Practices": {
        "keywords": ["dentist near me", "plastic surgeon", "dermatologist", "orthopedic doctor"],
        "content_focus": ["Procedures", "Before/after", "Patient reviews", "Insurance info"],
        "local_seo": True,
        "avg_patient_value": "$500 - $10,000"
    },
    "Home Services": {
        "keywords": ["plumber emergency", "HVAC repair", "roofing contractor", "electrician"],
        "content_focus": ["Service areas", "Pricing", "Emergency availability", "Certifications"],
        "local_seo": True,
        "avg_job_value": "$200 - $5,000"
    },
    "Financial Services": {
        "keywords": ["financial advisor", "tax accountant", "mortgage broker", "insurance agent"],
        "content_focus": ["Services", "Expertise", "Client success", "Market insights"],
        "local_seo": True,
        "avg_client_value": "$1,000 - $25,000"
    }
}

print("\n🏢 Default: Law Firm SEO Optimization")
print("\nTop Law Firm Keywords by Practice Area:\n")

law_keywords = [
    ("Personal Injury", ["car accident lawyer", "slip and fall attorney", "injury claim"], "$15-50/click"),
    ("Family Law", ["divorce lawyer near me", "child custody attorney", "family court"], "$10-30/click"),
    ("Criminal Defense", ["DUI lawyer", "criminal defense attorney", "felony lawyer"], "$20-60/click"),
    ("Immigration", ["immigration lawyer", "green card attorney", "deportation defense"], "$8-25/click"),
    ("Business Law", ["business lawyer", "contract attorney", "corporate counsel"], "$12-35/click")
]

for practice, keywords, cpc in law_keywords:
    print(f"{practice}:")
    print(f"  Keywords: {', '.join(keywords)}")
    print(f"  Avg CPC: {cpc}")
    print(f"  Competition: Very High\n")

print("\n\n📊 SEO PROJECT DASHBOARD")
print("=" * 50)

print("\n🌐 Project: Smith & Associates Law Firm")
print("   Domain: smithlawfirm.com")
print("   Location: Los Angeles, CA")
print("   Competitors: 3 tracked")

print("\n📈 Current Performance:\n")

metrics = [
    ("Organic Traffic", "12,450/mo", "+18%", "📈"),
    ("Keywords Ranking", "245", "+32", "📈"),
    ("Top 3 Rankings", "18", "+5", "📈"),
    ("Top 10 Rankings", "67", "+12", "📈"),
    ("Domain Authority", "42/100", "+3", "📈"),
    ("Site Health Score", "88/100", "+5", "📈")
]

print("Metric               Current    Change   Trend")
print("-" * 50)
for metric, current, change, trend in metrics:
    print(f"{metric:<20} {current:<10} {change:<8} {trend}")

print("\n\n🔎 KEYWORD RANKINGS")
print("=" * 50)

print("\n📍 Location: Los Angeles, CA")
print("🖥️ Device: Desktop + Mobile\n")

rankings = [
    ("los angeles personal injury lawyer", 2, 3, "↑", 2400, "$45.20"),
    ("car accident attorney los angeles", 1, 4, "↑", 1900, "$52.30"),
    ("slip and fall lawyer near me", 5, 5, "→", 880, "$38.50"),
    ("motorcycle accident attorney", 3, 7, "↑", 720, "$41.00"),
    ("wrongful death lawyer los angeles", 8, 12, "↑", 590, "$48.75"),
    ("construction accident attorney", 11, 18, "↑", 480, "$36.20"),
    ("medical malpractice lawyer la", 15, 22, "↑", 390, "$55.00"),
    ("truck accident attorney", 19, 35, "↑", 320, "$43.50")
]

print("Keyword                               Pos  Prev  △   Volume  CPC")
print("-" * 70)
for keyword, pos, prev, change, volume, cpc in rankings:
    print(f"{keyword:<35} {pos:>3}  {prev:>4}  {change}  {volume:>6}  {cpc}")

print("\n🎯 Ranking Opportunities:")
print("  • 'injury lawyer los angeles' - Position 11 (Page 2)")
print("  • 'accident attorney near me' - Position 13 (Page 2)")
print("  • 'best personal injury lawyer' - Position 16 (Page 2)")

print("\n\n🏗️ TECHNICAL SEO AUDIT")
print("=" * 50)

print("\n🔍 Last Audit: January 20, 2024")
print("📊 Site Health Score: 88/100\n")

audit_issues = [
    ("Critical Issues (2)", [
        "❌ 5 pages with duplicate title tags",
        "❌ 3 pages returning 404 errors"
    ]),
    ("Warnings (8)", [
        "⚠️ 12 images missing alt text",
        "⚠️ 7 pages with thin content (<300 words)",
        "⚠️ 4 pages with slow load time (>3s)",
        "⚠️ 9 internal links broken"
    ]),
    ("Opportunities (15)", [
        "💡 Add schema markup to attorney profiles",
        "💡 Optimize 18 images (save 2.3MB)",
        "💡 Implement lazy loading",
        "💡 Add FAQ schema to practice area pages"
    ])
]

for category, issues in audit_issues:
    print(f"{category}:")
    for issue in issues:
        print(f"  {issue}")
    print()

print("\n\n✍️ AI CONTENT OPTIMIZATION")
print("=" * 50)

print("\n📄 Page: /personal-injury-lawyer-los-angeles")
print("🎯 Target Keyword: 'los angeles personal injury lawyer'")
print("📊 Optimization Score: 76/100\n")

print("🤖 AI Recommendations:\n")

optimizations = [
    ("Title Tag Suggestions:", [
        "Los Angeles Personal Injury Lawyer | Free Consultation | Smith Law",
        "Top Personal Injury Attorney in LA | 98% Success Rate | Smith Law",
        "Experienced Los Angeles Injury Lawyers | No Fee Unless We Win"
    ]),
    ("Meta Description Suggestions:", [
        "Award-winning Los Angeles personal injury lawyers with 30+ years experience. Free consultation, no fees unless we win. Call (310) 555-0123.",
        "Get maximum compensation with LA's top injury attorneys. $500M+ recovered. Available 24/7. Spanish speaking. Free case review.",
        "Injured in Los Angeles? Our personal injury lawyers fight for you. 98% success rate, 5-star reviews. Se habla español."
    ]),
    ("Content Improvements:", [
        "Add section on recent case results with settlement amounts",
        "Include more local LA references and landmarks",
        "Add FAQ section targeting voice search queries",
        "Expand content from 850 to 1,500+ words",
        "Add client testimonial videos"
    ]),
    ("LSI Keywords to Include:", [
        "accident attorney", "injury claim", "compensation",
        "negligence", "damages", "settlement", "lawsuit",
        "medical bills", "pain and suffering", "free consultation"
    ])
]

for category, suggestions in optimizations:
    print(f"{category}")
    for i, suggestion in enumerate(suggestions, 1):
        if isinstance(suggestion, str) and len(suggestion) > 60:
            print(f"  {i}. {suggestion}")
        else:
            print(f"  • {suggestion}")
    print()

print("\n\n🔗 BACKLINK PROFILE")
print("=" * 50)

print("\n📊 Backlink Summary:")
print("  • Total Backlinks: 1,847")
print("  • Referring Domains: 423")
print("  • Domain Authority: 42")
print("  • Trust Flow: 38")

print("\n🏆 Top Backlinks:\n")

backlinks = [
    ("Los Angeles Times", "la-times.com", 89, "Editorial mention", "DoFollow"),
    ("State Bar of California", "calbar.ca.gov", 85, "Attorney profile", "DoFollow"),
    ("Avvo", "avvo.com", 82, "Lawyer directory", "DoFollow"),
    ("UCLA Law", "law.ucla.edu", 78, "Alumni spotlight", "DoFollow"),
    ("Chamber of Commerce", "lachamber.com", 72, "Member listing", "DoFollow")
]

print("Source                    Domain           DA   Context           Type")
print("-" * 70)
for source, domain, da, context, type in backlinks:
    print(f"{source:<25} {domain:<16} {da}   {context:<17} {type}")

print("\n🚨 Toxic Backlinks Found: 23")
print("   Action: Disavow file created")

print("\n\n👁️ COMPETITOR ANALYSIS")
print("=" * 50)

competitors = [
    {
        "name": "Johnson Legal Group",
        "domain": "johnsonlegal.com",
        "traffic": "18,500/mo",
        "keywords": 312,
        "da": 45,
        "strengths": ["Strong local citations", "Video content", "Fast site speed"],
        "weaknesses": ["Thin content", "Poor mobile UX", "Few backlinks"]
    },
    {
        "name": "LA Injury Attorneys",
        "domain": "lainjurylaw.com",
        "traffic": "15,200/mo",
        "keywords": 287,
        "da": 41,
        "strengths": ["Good content depth", "Schema markup", "Social proof"],
        "weaknesses": ["Slow load times", "No HTTPS", "Dated design"]
    }
]

for comp in competitors:
    print(f"\n🏢 {comp['name']}")
    print(f"   Domain: {comp['domain']}")
    print(f"   Traffic: {comp['traffic']}")
    print(f"   Keywords: {comp['keywords']}")
    print(f"   DA: {comp['da']}")
    print(f"\n   Strengths: {', '.join(comp['strengths'])}")
    print(f"   Weaknesses: {', '.join(comp['weaknesses'])}")

print("\n\n💡 Content Gap Opportunities:")
print("  • 'motorcycle accident lawyer los angeles' - Competitors rank, we don't")
print("  • 'uber accident attorney' - New trend, no competition")
print("  • 'pedestrian accident lawyer' - Low competition")
print("  • Spanish language content - Underserved market")

print("\n\n📍 LOCAL SEO")
print("=" * 50)

print("\n🗺️ Google My Business Performance:")
print("  • Views: 8,450/mo (+22%)")
print("  • Clicks: 1,230/mo (+18%)")
print("  • Calls: 456/mo (+25%)")
print("  • Direction Requests: 234/mo (+15%)")
print("  • Reviews: 127 (4.8★)")

print("\n📍 Local Pack Rankings:")
local_rankings = [
    ("personal injury lawyer", "Los Angeles", 2),
    ("car accident attorney", "Beverly Hills", 1),
    ("injury lawyer near me", "Santa Monica", 3),
    ("accident attorney", "Downtown LA", 2),
    ("slip and fall lawyer", "Hollywood", 4)
]

print("\nQuery                    Location        Rank")
print("-" * 45)
for query, location, rank in local_rankings:
    print(f"{query:<24} {location:<15} #{rank}")

print("\n\n📈 PERFORMANCE TRACKING")
print("=" * 50)

print("\n📊 Organic Traffic Growth (6 months):\n")

months = ["Aug", "Sep", "Oct", "Nov", "Dec", "Jan"]
traffic = [8200, 8900, 9600, 10400, 11200, 12450]

for month, visits in zip(months, traffic):
    bar = "█" * (visits // 500)
    print(f"{month}: {bar} {visits:,}")

print("\n💰 ROI Metrics:")
print("  • Organic Leads: 234/mo")
print("  • Avg Case Value: $12,500")
print("  • Close Rate: 22%")
print("  • Monthly Revenue from SEO: ~$644,000")
print("  • SEO Investment: $8,500/mo")
print("  • ROI: 7,476%")

print("\n\n🎯 ACTION PLAN")
print("=" * 50)

print("\n📋 Priority Tasks:\n")

tasks = [
    ("🔴 Critical", [
        "Fix duplicate title tags on practice area pages",
        "Resolve 404 errors and implement redirects",
        "Submit updated sitemap"
    ]),
    ("🟡 High Priority", [
        "Optimize page speed (target <2s load time)",
        "Add schema markup to all attorney profiles",
        "Create content for top gap keywords",
        "Build citations on legal directories"
    ]),
    ("🟢 Ongoing", [
        "Publish 2 blog posts per week",
        "Monitor and respond to reviews",
        "Build 10-15 quality backlinks/month",
        "Update Google My Business weekly"
    ])
]

for priority, items in tasks:
    print(f"{priority}:")
    for item in items:
        print(f"  • {item}")
    print()

print("\n\n🚀 QUICK START COMMANDS")
print("=" * 50)

print("\n# Create SEO Project")
print("curl -X POST https://api.hodos.ai/seo/projects \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print('    "name": "My Law Firm SEO",')
print('    "domain": "mylawfirm.com",')
print('    "competitors": ["competitor1.com", "competitor2.com"],')
print('    "target_location": "Los Angeles, CA"')
print("  }'")

print("\n# Keyword Research")
print("curl -X POST https://api.hodos.ai/seo/keywords/research \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print('    "seed_keywords": ["personal injury lawyer", "car accident attorney"],')
print('    "include_questions": true,')
print('    "include_related": true')
print("  }'")

print("\n# Run Site Audit")
print("curl -X POST https://api.hodos.ai/seo/projects/{project_id}/audit \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN'")

print("\n# Get Content Optimization")
print("curl -X POST https://api.hodos.ai/seo/content/optimize \\")
print("  -H 'Authorization: Bearer YOUR_TOKEN' \\")
print("  -d '{")
print('    "page_id": "page_123",')
print('    "target_keyword": "los angeles personal injury lawyer"')
print("  }'")

print("\n🏆 Complete 360° SEO Platform - Dominate Search Results\n")