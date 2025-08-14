#!/usr/bin/env python3
"""Demo of Billing and Subscription System.
"""

print("\n💳 HODOS BILLING & SUBSCRIPTIONS")
print("=" * 70)
print("Flexible pricing with usage-based AI credits\n")

print("📋 SUBSCRIPTION PLANS")
print("=" * 50)

plans = [
    {
        "name": "FREE TRIAL",
        "price": "$0",
        "duration": "14 days",
        "features": [
            "✓ 100 AI content generations",
            "✓ 10 AI images",
            "✓ 2 platforms",
            "✓ 5 campaigns",
            "✓ Basic analytics",
            "✗ White-label",
            "✗ API access",
        ],
    },
    {
        "name": "STARTER",
        "price": "$49/month",
        "annual": "$470/year",
        "features": [
            "✓ 1,000 AI content generations",
            "✓ 100 AI images",
            "✓ 50 optimization runs",
            "✓ 2 platforms",
            "✓ 10 campaigns",
            "✓ 1 user",
            "✓ Email support",
        ],
    },
    {
        "name": "PROFESSIONAL",
        "price": "$199/month",
        "annual": "$1,990/year",
        "features": [
            "✓ 5,000 AI content generations",
            "✓ 500 AI images",
            "✓ 200 optimization runs",
            "✓ All platforms",
            "✓ Unlimited campaigns",
            "✓ 5 users",
            "✓ White-label ($299 add-on)",
            "✓ Priority support",
        ],
    },
    {
        "name": "ENTERPRISE",
        "price": "Custom",
        "annual": "Contact sales",
        "features": [
            "✓ Unlimited AI usage",
            "✓ All platforms",
            "✓ Unlimited everything",
            "✓ Unlimited users",
            "✓ White-label included",
            "✓ API access",
            "✓ Dedicated support",
            "✓ Custom integrations",
        ],
    },
]

for plan in plans:
    print(f"\n🎯 {plan['name']}")
    print(f"   Price: {plan['price']}")
    if "annual" in plan:
        print(f"   Annual: {plan['annual']} (Save 20%)")
    if "duration" in plan:
        print(f"   Duration: {plan['duration']}")
    print("\n   Features:")
    for feature in plan["features"]:
        print(f"   {feature}")

print("\n\n💰 USAGE-BASED PRICING")
print("=" * 50)

print("\n📊 AI Credit System:")
print("  • 1 credit = 1 content generation")
print("  • 10 credits = 1 AI image")
print("  • 5 credits = 1 optimization run")
print("  • 0.1 credit = 1 API call")

print("\n💳 Additional Credits:")
print("  • 1,000 credits = $10")
print("  • 5,000 credits = $40 (20% off)")
print("  • 10,000 credits = $70 (30% off)")
print("  • 50,000 credits = $300 (40% off)")

print("\n\n🎁 PROMOTIONAL OFFERS")
print("=" * 50)

promos = [
    ("LAUNCH50", "50% off first 3 months", "New customers only"),
    ("ANNUAL20", "20% off annual plans", "All plans"),
    ("TEAM25", "25% off for 5+ users", "Professional & Enterprise"),
    ("STUDENT", "50% student discount", "With valid .edu email"),
    ("NONPROFIT", "30% nonprofit discount", "501(c)(3) organizations"),
]

print("\nActive Promotions:")
for code, discount, eligibility in promos:
    print(f"\n  Code: {code}")
    print(f"  Discount: {discount}")
    print(f"  Eligibility: {eligibility}")

print("\n\n📈 USAGE TRACKING")
print("=" * 50)

print("\n🔍 Real-Time Usage Dashboard:")
print("  • AI Content: 487/1,000 credits used (48.7%)")
print("  • AI Images: 23/100 credits used (23%)")
print("  • Optimization: 12/50 runs used (24%)")
print("  • API Calls: 1,234/10,000 calls (12.3%)")

print("\n📊 Usage Alerts:")
print("  ⚠️  At 80% - Email notification")
print("  🚨 At 90% - Dashboard warning")
print("  🛑 At 100% - Feature disabled (or auto-purchase)")

print("\n\n💳 PAYMENT METHODS")
print("=" * 50)

print("\n🏦 Accepted Payment Methods:")
print("  • Credit/Debit Cards (Visa, MasterCard, Amex)")
print("  • Bank Transfer (ACH)")
print("  • PayPal")
print("  • Wire Transfer (Enterprise)")
print("  • Cryptocurrency (Coming soon)")

print("\n🔒 Security Features:")
print("  • PCI DSS compliant")
print("  • Secure tokenization")
print("  • 3D Secure authentication")
print("  • Fraud detection")
print("  • SSL encryption")

print("\n\n📄 BILLING FEATURES")
print("=" * 50)

print("\n📧 Invoice Management:")
print("  • Automatic monthly invoices")
print("  • Customizable billing details")
print("  • Multi-currency support")
print("  • Tax calculation")
print("  • PDF downloads")

print("\n💼 Team Billing:")
print("  • Consolidated billing")
print("  • Department cost allocation")
print("  • Usage reports by user")
print("  • Budget alerts")
print("  • Approval workflows")

print("\n\n🔄 SUBSCRIPTION MANAGEMENT")
print("=" * 50)

print("\n⚙️ Self-Service Options:")
print("  • Upgrade/downgrade anytime")
print("  • Add/remove users")
print("  • Purchase additional credits")
print("  • Update payment methods")
print("  • Download invoices")
print("  • Cancel anytime")

print("\n📊 Billing Analytics:")
print("  • Monthly spend trends")
print("  • Cost per conversion")
print("  • ROI by feature")
print("  • Department breakdown")
print("  • Forecasting")

print("\n\n🛠️ API ENDPOINTS")
print("=" * 50)

endpoints = [
    ("GET", "/api/v1/billing/plans", "List subscription plans"),
    ("POST", "/api/v1/billing/subscriptions/create", "Create subscription"),
    ("PUT", "/api/v1/billing/subscriptions/{id}", "Update subscription"),
    ("POST", "/api/v1/billing/subscriptions/{id}/cancel", "Cancel subscription"),
    ("POST", "/api/v1/billing/usage/record", "Record usage"),
    ("GET", "/api/v1/billing/usage/{workspace_id}", "Get usage summary"),
    ("POST", "/api/v1/billing/coupons/apply", "Apply coupon code"),
    ("GET", "/api/v1/billing/invoices/{workspace_id}", "List invoices"),
]

for method, path, desc in endpoints:
    print(f"\n{method} {path}")
    print(f"└── {desc}")

print("\n\n💡 ENTERPRISE BENEFITS")
print("=" * 50)

print("• Volume discounts")
print("• Custom payment terms (NET 30/60/90)")
print("• Dedicated account manager")
print("• Custom contracts")
print("• SLA guarantees")
print("• Priority support")
print("• Training included")
print("• Custom integrations")

print("\n\n✅ WHY CHOOSE HODOS?")
print("=" * 50)

print("• No hidden fees")
print("• Transparent usage tracking")
print("• Flexible plans that grow with you")
print("• Cancel anytime, no questions")
print("• Usage rollover available")
print("• Team collaboration included")
print("• Free migration assistance")
print("• 30-day money-back guarantee")

print("\n📚 Full API Documentation: http://localhost:8001/docs")
print("💳 Billing Portal: http://localhost:3002/billing")
print("📞 Sales: sales@hodos.ai")

print("\n✨ HODOS Marketing - Pricing That Scales With Your Success\n")
