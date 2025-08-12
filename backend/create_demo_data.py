"""
Create demo data for HODOS Marketing Platform
"""

import asyncio
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import engine, Base
from core.security import get_password_hash
from models.user import User
from models.workspace import Workspace
from models.campaign import Campaign, CampaignStatus, Platform


async def create_demo_users(session: AsyncSession):
    """Create demo users"""
    demo_users = [
        {
            "email": "admin@hodos.demo",
            "name": "Admin User",
            "password": "Admin123!@#",
            "is_superuser": True
        },
        {
            "email": "john@hodos.demo",
            "name": "John Marketing",
            "password": "User123!@#",
            "is_superuser": False
        },
        {
            "email": "sarah@hodos.demo",
            "name": "Sarah Designer",
            "password": "User123!@#",
            "is_superuser": False
        }
    ]
    
    users = []
    for user_data in demo_users:
        user = User(
            email=user_data["email"],
            name=user_data["name"],
            hashed_password=get_password_hash(user_data["password"]),
            is_active=True,
            is_superuser=user_data["is_superuser"]
        )
        session.add(user)
        users.append(user)
    
    await session.commit()
    print(f"✅ Created {len(users)} demo users")
    return users


async def create_demo_workspaces(session: AsyncSession, users):
    """Create demo workspaces"""
    workspaces = [
        {
            "name": "TechStart Inc.",
            "description": "B2B SaaS Marketing",
            "owner": users[0]
        },
        {
            "name": "Fashion Forward",
            "description": "E-commerce Fashion Brand",
            "owner": users[1]
        },
        {
            "name": "Health & Wellness Co",
            "description": "Wellness Product Marketing",
            "owner": users[2]
        }
    ]
    
    created_workspaces = []
    for ws_data in workspaces:
        workspace = Workspace(
            name=ws_data["name"],
            description=ws_data["description"],
            owner_id=ws_data["owner"].id
        )
        session.add(workspace)
        created_workspaces.append(workspace)
    
    await session.commit()
    print(f"✅ Created {len(created_workspaces)} demo workspaces")
    return created_workspaces


async def create_demo_campaigns(session: AsyncSession, workspaces):
    """Create demo campaigns"""
    campaign_templates = [
        {
            "name": "Summer Sale 2024",
            "description": "Boost summer product sales with targeted ads",
            "objective": "conversions",
            "platforms": [Platform.FACEBOOK, Platform.GOOGLE],
            "status": CampaignStatus.ACTIVE,
            "budget": 5000.00
        },
        {
            "name": "Brand Awareness Campaign",
            "description": "Increase brand visibility across social platforms",
            "objective": "awareness",
            "platforms": [Platform.FACEBOOK, Platform.LINKEDIN],
            "status": CampaignStatus.ACTIVE,
            "budget": 3000.00
        },
        {
            "name": "Holiday Product Launch",
            "description": "Launch new product line for holiday season",
            "objective": "traffic",
            "platforms": [Platform.GOOGLE, Platform.TIKTOK],
            "status": CampaignStatus.DRAFT,
            "budget": 10000.00
        },
        {
            "name": "Lead Generation Q4",
            "description": "Generate qualified B2B leads",
            "objective": "leads",
            "platforms": [Platform.LINKEDIN],
            "status": CampaignStatus.ACTIVE,
            "budget": 7500.00
        },
        {
            "name": "App Install Campaign",
            "description": "Drive mobile app installations",
            "objective": "app_installs",
            "platforms": [Platform.FACEBOOK, Platform.GOOGLE],
            "status": CampaignStatus.PAUSED,
            "budget": 4000.00
        }
    ]
    
    campaigns = []
    for workspace in workspaces:
        # Create 2-3 campaigns per workspace
        num_campaigns = random.randint(2, 3)
        selected_templates = random.sample(campaign_templates, num_campaigns)
        
        for template in selected_templates:
            # Randomize dates
            start_date = datetime.utcnow() - timedelta(days=random.randint(0, 30))
            
            campaign = Campaign(
                workspace_id=workspace.id,
                name=f"{template['name']} - {workspace.name}",
                description=template["description"],
                objective=template["objective"],
                platform=random.choice(template["platforms"]),
                status=template["status"],
                budget=template["budget"],
                start_date=start_date,
                end_date=start_date + timedelta(days=random.randint(30, 90)),
                created_by_id=workspace.owner_id
            )
            
            # Add some metrics for active campaigns
            if campaign.status == CampaignStatus.ACTIVE:
                campaign.impressions = random.randint(10000, 100000)
                campaign.clicks = int(campaign.impressions * random.uniform(0.01, 0.05))
                campaign.conversions = int(campaign.clicks * random.uniform(0.02, 0.10))
                campaign.spend = campaign.budget * random.uniform(0.3, 0.8)
            
            session.add(campaign)
            campaigns.append(campaign)
    
    await session.commit()
    print(f"✅ Created {len(campaigns)} demo campaigns")
    return campaigns


async def main():
    """Create all demo data"""
    print("🚀 Creating demo data for HODOS Marketing Platform...")
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create demo data
    async with AsyncSession(engine) as session:
        # Check if data already exists
        result = await session.execute("SELECT COUNT(*) FROM users")
        count = result.scalar()
        
        if count > 0:
            print("⚠️  Demo data already exists. Skipping...")
            return
        
        # Create demo data
        users = await create_demo_users(session)
        workspaces = await create_demo_workspaces(session, users)
        campaigns = await create_demo_campaigns(session, workspaces)
    
    print("\n✅ Demo data created successfully!")
    print("\n📧 Demo Login Credentials:")
    print("   Admin: admin@hodos.demo / Admin123!@#")
    print("   User1: john@hodos.demo / User123!@#")
    print("   User2: sarah@hodos.demo / User123!@#")
    print("\n🎯 Features to try:")
    print("   - Login with different users")
    print("   - View campaign analytics")
    print("   - Create new campaigns")
    print("   - Generate AI content")
    print("   - Export analytics reports")


if __name__ == "__main__":
    asyncio.run(main())