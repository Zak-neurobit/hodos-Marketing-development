"""
Business Profile Service
Helps businesses define their identity, values, and brand
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
import openai
from openai import AsyncOpenAI
import json

from models import Workspace
from models.business_profile import (
    BusinessProfile, BrandIdentity, ServiceOffering, ClientPersona,
    BrandingWizardProgress, IndustryTemplate, BusinessStage, IndustryType
)
from core.config import settings


class BusinessProfileService:
    """Service for business profiling and branding"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.templates = self._load_industry_templates()
    
    # Business Profile Creation
    
    async def create_or_update_profile(
        self,
        workspace_id: str,
        profile_data: Dict[str, Any],
        db: AsyncSession
    ) -> BusinessProfile:
        """Create or update business profile"""
        
        # Check if profile exists
        result = await db.execute(
            select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
        )
        profile = result.scalar_one_or_none()
        
        if not profile:
            profile = BusinessProfile(workspace_id=workspace_id)
            db.add(profile)
        
        # Update fields
        for key, value in profile_data.items():
            if hasattr(profile, key):
                setattr(profile, key, value)
        
        # Calculate completion percentage
        profile.profile_completion = self._calculate_profile_completion(profile)
        
        await db.commit()
        return profile
    
    # AI-Powered Assistance
    
    async def generate_mission_statement(
        self,
        business_name: str,
        industry: str,
        services: List[str],
        values: List[str],
        target_audience: str
    ) -> List[str]:
        """Generate mission statement suggestions using AI"""
        
        prompt = f"""
        Generate 3 compelling mission statements for {business_name}, a {industry} company.
        
        Services offered: {', '.join(services)}
        Core values: {', '.join(values)}
        Target audience: {target_audience}
        
        Each mission statement should be:
        - Clear and concise (1-2 sentences)
        - Action-oriented
        - Reflect the company's purpose and values
        - Resonate with the target audience
        
        Format: Return only the 3 mission statements, one per line.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a branding expert helping businesses define their mission."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=300
        )
        
        missions = response.choices[0].message.content.strip().split('\n')
        return [m.strip() for m in missions if m.strip()][:3]
    
    async def generate_vision_statement(
        self,
        business_name: str,
        industry: str,
        mission: str,
        goals: List[str]
    ) -> List[str]:
        """Generate vision statement suggestions using AI"""
        
        prompt = f"""
        Generate 3 inspiring vision statements for {business_name}, a {industry} company.
        
        Mission: {mission}
        Long-term goals: {', '.join(goals)}
        
        Each vision statement should be:
        - Future-focused and aspirational
        - Specific to the company's industry
        - Memorable and inspiring
        - 1-2 sentences maximum
        
        Format: Return only the 3 vision statements, one per line.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a branding expert helping businesses define their vision."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=300
        )
        
        visions = response.choices[0].message.content.strip().split('\n')
        return [v.strip() for v in visions if v.strip()][:3]
    
    async def generate_core_values(
        self,
        business_name: str,
        industry: str,
        company_culture: str
    ) -> List[Dict[str, str]]:
        """Generate core values suggestions using AI"""
        
        prompt = f"""
        Generate 5 core values for {business_name}, a {industry} company with a {company_culture} culture.
        
        For each value provide:
        1. The value (1-2 words)
        2. A brief description (1 sentence)
        
        Format as JSON array:
        [
            {{"value": "Excellence", "description": "We strive for excellence in everything we do."}},
            ...
        ]
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a branding expert helping businesses define their core values."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=400
        )
        
        try:
            values = json.loads(response.choices[0].message.content)
            return values[:5]
        except:
            # Fallback values
            return [
                {"value": "Integrity", "description": "We act with honesty and honor without compromise."},
                {"value": "Excellence", "description": "We deliver outstanding quality in all our work."},
                {"value": "Innovation", "description": "We embrace new ideas and creative solutions."},
                {"value": "Service", "description": "We are dedicated to serving our clients' needs."},
                {"value": "Growth", "description": "We continuously learn and improve."}
            ]
    
    async def generate_unique_value_proposition(
        self,
        business_name: str,
        industry: str,
        services: List[str],
        differentiators: List[str],
        target_audience: str
    ) -> List[str]:
        """Generate unique value proposition suggestions"""
        
        prompt = f"""
        Generate 3 unique value propositions for {business_name}, a {industry} company.
        
        Services: {', '.join(services)}
        Key differentiators: {', '.join(differentiators)}
        Target audience: {target_audience}
        
        Each UVP should:
        - Clearly state the benefit
        - Be specific and measurable when possible
        - Differentiate from competitors
        - Be compelling to the target audience
        - Be 1-2 sentences maximum
        
        Format: Return only the 3 UVPs, one per line.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a marketing expert crafting unique value propositions."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=300
        )
        
        uvps = response.choices[0].message.content.strip().split('\n')
        return [u.strip() for u in uvps if u.strip()][:3]
    
    async def generate_tagline(
        self,
        business_name: str,
        industry: str,
        uvp: str,
        brand_personality: List[str]
    ) -> List[str]:
        """Generate tagline suggestions"""
        
        prompt = f"""
        Generate 5 memorable taglines for {business_name}, a {industry} company.
        
        Value proposition: {uvp}
        Brand personality: {', '.join(brand_personality)}
        
        Each tagline should be:
        - 3-7 words maximum
        - Memorable and catchy
        - Reflect the brand personality
        - Communicate the core benefit
        
        Format: Return only the 5 taglines, one per line.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a creative copywriter specializing in brand taglines."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.9,
            max_tokens=200
        )
        
        taglines = response.choices[0].message.content.strip().split('\n')
        return [t.strip() for t in taglines if t.strip()][:5]
    
    # Industry-Specific Templates
    
    async def get_industry_template(
        self,
        industry: str,
        sub_industry: Optional[str] = None,
        db: AsyncSession = None
    ) -> Optional[IndustryTemplate]:
        """Get industry-specific template"""
        
        query = select(IndustryTemplate).where(
            IndustryTemplate.industry == industry
        )
        
        if sub_industry:
            query = query.where(IndustryTemplate.sub_industry == sub_industry)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def apply_industry_template(
        self,
        workspace_id: str,
        template_id: str,
        db: AsyncSession
    ) -> BusinessProfile:
        """Apply industry template to business profile"""
        
        # Get template
        result = await db.execute(
            select(IndustryTemplate).where(IndustryTemplate.id == template_id)
        )
        template = result.scalar_one_or_none()
        
        if not template:
            raise ValueError("Template not found")
        
        # Get or create profile
        result = await db.execute(
            select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
        )
        profile = result.scalar_one_or_none()
        
        if not profile:
            profile = BusinessProfile(workspace_id=workspace_id)
            db.add(profile)
        
        # Apply template values
        profile.industry = template.industry
        profile.sub_industry = template.sub_industry
        
        if template.mission_template and not profile.mission_statement:
            profile.mission_statement = template.mission_template
        
        if template.vision_template and not profile.vision_statement:
            profile.vision_statement = template.vision_template
        
        if template.values_template and not profile.core_values:
            profile.core_values = template.values_template
        
        if template.service_standards_template and not profile.service_standards:
            profile.service_standards = template.service_standards_template
        
        # Update template usage
        template.usage_count += 1
        
        await db.commit()
        return profile
    
    # Brand Identity
    
    async def create_brand_identity(
        self,
        business_profile_id: str,
        brand_data: Dict[str, Any],
        db: AsyncSession
    ) -> BrandIdentity:
        """Create or update brand identity"""
        
        # Check if exists
        result = await db.execute(
            select(BrandIdentity).where(
                BrandIdentity.business_profile_id == business_profile_id
            )
        )
        brand = result.scalar_one_or_none()
        
        if not brand:
            brand = BrandIdentity(business_profile_id=business_profile_id)
            db.add(brand)
        
        # Update fields
        for key, value in brand_data.items():
            if hasattr(brand, key):
                setattr(brand, key, value)
        
        await db.commit()
        return brand
    
    async def suggest_color_palette(
        self,
        industry: str,
        brand_personality: List[str],
        preferences: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Suggest color palettes based on industry and personality"""
        
        # Industry-specific color psychology
        industry_colors = {
            "law_firm": {
                "traditional": ["#1a365d", "#2c5282", "#8b0000", "#daa520"],
                "modern": ["#2d3748", "#4a5568", "#e53e3e", "#3182ce"],
                "friendly": ["#2b6cb5", "#5994ce", "#7fb3d5", "#f7fafc"]
            },
            "medical_practice": {
                "trust": ["#0077b6", "#00b4d8", "#90e0ef", "#caf0f8"],
                "caring": ["#48bb78", "#68d391", "#9ae6b4", "#f0fff4"],
                "professional": ["#2d3748", "#4a5568", "#718096", "#e2e8f0"]
            },
            "financial_services": {
                "corporate": ["#1a365d", "#2c5282", "#2d3748", "#cbd5e0"],
                "wealth": ["#744210", "#975a16", "#d69e2e", "#faf089"],
                "modern": ["#5a67d8", "#667eea", "#7f9cf5", "#e0e7ff"]
            }
        }
        
        # Get base colors for industry
        base_colors = industry_colors.get(industry, industry_colors["law_firm"])
        
        # Adjust based on personality
        palettes = []
        
        if "professional" in brand_personality:
            palettes.append({
                "name": "Professional Authority",
                "primary": base_colors["traditional"][0],
                "secondary": base_colors["traditional"][1],
                "accent": base_colors["traditional"][2],
                "neutrals": ["#f7fafc", "#e2e8f0", "#cbd5e0", "#2d3748"]
            })
        
        if "modern" in brand_personality or "innovative" in brand_personality:
            palettes.append({
                "name": "Modern Sophistication",
                "primary": base_colors.get("modern", base_colors["traditional"])[0],
                "secondary": base_colors.get("modern", base_colors["traditional"])[1],
                "accent": "#38b2ac",
                "neutrals": ["#ffffff", "#f7fafc", "#e2e8f0", "#1a202c"]
            })
        
        if "friendly" in brand_personality or "approachable" in brand_personality:
            palettes.append({
                "name": "Approachable Expert",
                "primary": base_colors.get("friendly", base_colors["traditional"])[0],
                "secondary": base_colors.get("friendly", base_colors["traditional"])[1],
                "accent": "#ed8936",
                "neutrals": ["#fffdf7", "#fef5e7", "#feebc8", "#744210"]
            })
        
        return palettes
    
    async def suggest_fonts(
        self,
        industry: str,
        brand_personality: List[str]
    ) -> List[Dict[str, Any]]:
        """Suggest font combinations"""
        
        font_combinations = []
        
        # Professional/Traditional
        if "professional" in brand_personality or "traditional" in brand_personality:
            font_combinations.append({
                "name": "Classic Professional",
                "primary": "Playfair Display",
                "secondary": "Open Sans",
                "description": "Elegant serif for headlines with clean sans-serif for body"
            })
            font_combinations.append({
                "name": "Trusted Authority",
                "primary": "Merriweather",
                "secondary": "Source Sans Pro",
                "description": "Readable serif with professional sans-serif"
            })
        
        # Modern/Clean
        if "modern" in brand_personality or "innovative" in brand_personality:
            font_combinations.append({
                "name": "Modern Minimal",
                "primary": "Montserrat",
                "secondary": "Lato",
                "description": "Clean, geometric sans-serif pairing"
            })
            font_combinations.append({
                "name": "Tech Forward",
                "primary": "Poppins",
                "secondary": "Inter",
                "description": "Contemporary sans-serif combination"
            })
        
        # Friendly/Approachable
        if "friendly" in brand_personality or "approachable" in brand_personality:
            font_combinations.append({
                "name": "Warm & Welcoming",
                "primary": "Nunito",
                "secondary": "Roboto",
                "description": "Rounded, friendly fonts that feel approachable"
            })
        
        return font_combinations
    
    # Client Personas
    
    async def generate_client_personas(
        self,
        business_profile_id: str,
        industry: str,
        services: List[str],
        db: AsyncSession
    ) -> List[ClientPersona]:
        """Generate client personas using AI"""
        
        # Law firm specific personas
        if industry == "law_firm":
            personas_data = await self._generate_law_firm_personas(services)
        else:
            personas_data = await self._generate_general_personas(industry, services)
        
        personas = []
        for i, persona_data in enumerate(personas_data):
            persona = ClientPersona(
                business_profile_id=business_profile_id,
                persona_name=persona_data["name"],
                description=persona_data["description"],
                age_range=persona_data.get("age_range", {"min": 25, "max": 65}),
                income_range=persona_data.get("income_range", {}),
                goals=persona_data.get("goals", []),
                challenges=persona_data.get("challenges", []),
                decision_factors=persona_data.get("decision_factors", []),
                is_primary=(i == 0),
                percentage_of_business=persona_data.get("percentage", 30)
            )
            db.add(persona)
            personas.append(persona)
        
        await db.commit()
        return personas
    
    async def _generate_law_firm_personas(
        self,
        services: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate personas specific to law firms"""
        
        prompt = f"""
        Generate 3 detailed client personas for a law firm offering: {', '.join(services)}
        
        For each persona provide:
        1. Name (descriptive like "The Injured Worker")
        2. Description (2-3 sentences)
        3. Demographics (age range, income range)
        4. Goals (what they want to achieve)
        5. Challenges (what problems they face)
        6. Decision factors (what matters when choosing a lawyer)
        7. Estimated percentage of business
        
        Format as JSON array.
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": "You are a marketing expert specializing in law firm client personas."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=800
        )
        
        try:
            personas = json.loads(response.choices[0].message.content)
            return personas[:3]
        except:
            # Fallback personas for law firms
            return [
                {
                    "name": "The Accident Victim",
                    "description": "Recently injured in an accident, seeking compensation and justice.",
                    "age_range": {"min": 25, "max": 55},
                    "income_range": {"min": 30000, "max": 80000},
                    "goals": ["Get medical bills paid", "Receive fair compensation", "Hold responsible party accountable"],
                    "challenges": ["Dealing with insurance companies", "Medical recovery", "Lost wages"],
                    "decision_factors": ["Free consultation", "No win no fee", "Track record", "Reviews"],
                    "percentage": 40
                },
                {
                    "name": "The Small Business Owner",
                    "description": "Entrepreneur needing legal guidance for business matters.",
                    "age_range": {"min": 30, "max": 60},
                    "income_range": {"min": 50000, "max": 200000},
                    "goals": ["Protect business interests", "Ensure compliance", "Resolve disputes"],
                    "challenges": ["Complex regulations", "Contract issues", "Employment matters"],
                    "decision_factors": ["Industry expertise", "Responsive communication", "Fair pricing"],
                    "percentage": 30
                },
                {
                    "name": "The Family Protector",
                    "description": "Individual seeking help with family legal matters.",
                    "age_range": {"min": 30, "max": 50},
                    "income_range": {"min": 40000, "max": 100000},
                    "goals": ["Protect children's interests", "Fair asset division", "Peace of mind"],
                    "challenges": ["Emotional stress", "Complex procedures", "Future uncertainty"],
                    "decision_factors": ["Compassionate approach", "Experience", "Clear communication"],
                    "percentage": 30
                }
            ]
    
    # Wizard Progress
    
    async def update_wizard_progress(
        self,
        workspace_id: str,
        step: int,
        step_data: Dict[str, Any],
        db: AsyncSession
    ) -> BrandingWizardProgress:
        """Update branding wizard progress"""
        
        # Get or create progress
        result = await db.execute(
            select(BrandingWizardProgress).where(
                BrandingWizardProgress.workspace_id == workspace_id
            )
        )
        progress = result.scalar_one_or_none()
        
        if not progress:
            progress = BrandingWizardProgress(workspace_id=workspace_id)
            db.add(progress)
        
        # Update progress
        progress.current_step = step
        progress.last_activity = datetime.utcnow()
        
        # Store step data
        if not progress.step_data:
            progress.step_data = {}
        progress.step_data[f"step_{step}"] = step_data
        
        # Mark step as completed
        if step not in progress.completed_steps:
            progress.completed_steps = progress.completed_steps + [step]
        
        # Check if wizard is complete
        if step >= progress.total_steps:
            progress.status = "completed"
            progress.completed_at = datetime.utcnow()
            
            # Mark profile onboarding as complete
            result = await db.execute(
                select(BusinessProfile).where(BusinessProfile.workspace_id == workspace_id)
            )
            profile = result.scalar_one_or_none()
            if profile:
                profile.onboarding_completed = True
        
        await db.commit()
        return progress
    
    # Helper methods
    
    def _calculate_profile_completion(self, profile: BusinessProfile) -> int:
        """Calculate profile completion percentage"""
        
        fields = [
            profile.business_name,
            profile.industry,
            profile.mission_statement,
            profile.vision_statement,
            profile.core_values,
            profile.unique_value_proposition,
            profile.service_standards,
            profile.target_audience,
            profile.key_differentiators
        ]
        
        completed = sum(1 for field in fields if field)
        return int((completed / len(fields)) * 100)
    
    def _load_industry_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load pre-built industry templates"""
        
        return {
            "law_firm": {
                "mission": "To provide exceptional legal representation and protect the rights of our clients with integrity, dedication, and compassion.",
                "vision": "To be the most trusted law firm in our community, known for achieving justice and making a meaningful difference in our clients' lives.",
                "values": [
                    {"value": "Integrity", "description": "We uphold the highest ethical standards in all our actions."},
                    {"value": "Excellence", "description": "We deliver exceptional legal services and results."},
                    {"value": "Compassion", "description": "We treat every client with empathy and respect."},
                    {"value": "Justice", "description": "We fight tirelessly for what is right and fair."},
                    {"value": "Communication", "description": "We keep clients informed every step of the way."}
                ],
                "service_standards": [
                    "Free initial consultation",
                    "24-hour response time",
                    "No fees unless we win",
                    "Regular case updates",
                    "Transparent billing"
                ]
            },
            "medical_practice": {
                "mission": "To provide compassionate, high-quality healthcare that improves the lives of our patients and community.",
                "vision": "To be the healthcare provider of choice, setting the standard for patient-centered care and medical excellence.",
                "values": [
                    {"value": "Compassion", "description": "We care deeply about our patients' well-being."},
                    {"value": "Excellence", "description": "We pursue the highest standards of medical care."},
                    {"value": "Innovation", "description": "We embrace advances in medical technology and treatment."},
                    {"value": "Respect", "description": "We honor the dignity and choices of every patient."},
                    {"value": "Collaboration", "description": "We work together to achieve the best outcomes."}
                ],
                "service_standards": [
                    "Same-day appointments available",
                    "Minimal wait times",
                    "Follow-up care coordination",
                    "24/7 on-call service",
                    "Patient portal access"
                ]
            }
        }
    
    async def _generate_general_personas(
        self,
        industry: str,
        services: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate personas for non-law industries"""
        
        # Simplified for other industries
        return [
            {
                "name": "The Informed Decision Maker",
                "description": "Researches thoroughly before making purchasing decisions.",
                "age_range": {"min": 30, "max": 55},
                "goals": ["Find best value", "Long-term solution", "Reliable service"],
                "challenges": ["Too many options", "Unclear pricing", "Trust concerns"],
                "decision_factors": ["Reviews", "Expertise", "Price transparency"],
                "percentage": 40
            }
        ]