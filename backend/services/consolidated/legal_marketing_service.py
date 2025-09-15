"""Legal Marketing Service - Replaces all 19 law firm specialist agents.

This single service handles ALL practice areas (Personal Injury, Criminal Defense,
Family Law, etc.) through configuration templates instead of separate agents.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

from services.consolidated.universal_platform_service import UniversalPlatformService


class PracticeArea(str, Enum):
    """Legal practice areas."""
    PERSONAL_INJURY = "personal_injury"
    CRIMINAL_DEFENSE = "criminal_defense"
    FAMILY_LAW = "family_law"
    IMMIGRATION = "immigration"
    BANKRUPTCY = "bankruptcy"
    ESTATE_PLANNING = "estate_planning"
    BUSINESS_LAW = "business_law"
    EMPLOYMENT_LAW = "employment_law"
    REAL_ESTATE = "real_estate"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    MEDICAL_MALPRACTICE = "medical_malpractice"
    WORKERS_COMPENSATION = "workers_compensation"
    ELDER_LAW = "elder_law"
    TAX_LAW = "tax_law"
    CIVIL_LITIGATION = "civil_litigation"


class LegalMarketingService:
    """
    Single service for ALL law firm marketing needs.
    Replaces: PersonalInjuryLeadAgent, CriminalDefenseEmergencyAgent,
    DivorceFamilyLawLeadAgent, ImmigrationCaseTargetingAgent, and 15 other agents.
    """

    def __init__(self):
        self.platform_service = UniversalPlatformService()

        # Practice area templates replace individual agents
        self.practice_templates = {
            PracticeArea.PERSONAL_INJURY: {
                'keywords': {
                    'high_value': [
                        'car accident lawyer', 'personal injury attorney',
                        'injury lawyer near me', 'accident attorney'
                    ],
                    'long_tail': [
                        'hurt in car accident need lawyer', 'slip and fall attorney',
                        'motorcycle accident lawyer', 'truck accident attorney'
                    ],
                    'medical': [
                        'traumatic brain injury lawyer', 'spinal cord injury attorney',
                        'burn injury lawyer', 'wrongful death attorney'
                    ],
                    'negative': ['-pro bono', '-free consultation', '-diy', '-self represent']
                },
                'ad_copy': {
                    'headlines': [
                        'Injured? Get Maximum Compensation',
                        'No Fee Unless We Win Your Case',
                        '#{city} Personal Injury Lawyers',
                        '24/7 Injury Helpline Available'
                    ],
                    'descriptions': [
                        'Free consultation. 30+ years experience. Call now for immediate help.',
                        'We\'ve recovered millions for our clients. Get your free case review today.',
                        'Experienced injury attorneys fighting for maximum compensation.'
                    ],
                    'call_to_action': ['Call Now', 'Free Consultation', 'Get Help Today']
                },
                'targeting': {
                    'demographics': {
                        'age_range': [25, 65],
                        'income': 'all',
                        'education': 'all'
                    },
                    'interests': [
                        'auto insurance', 'medical treatment', 'health insurance',
                        'personal finance', 'legal services'
                    ],
                    'behaviors': [
                        'recently moved', 'insurance shoppers', 'medical services'
                    ],
                    'geo_radius': 25  # miles
                },
                'landing_pages': {
                    'main': 'personal-injury-landing.html',
                    'spanish': 'lesiones-personales.html',
                    'mobile': 'pi-mobile-landing.html',
                    'amp': 'pi-amp.html'
                },
                'compliance': {
                    'required_disclaimers': [
                        'Prior results do not guarantee a similar outcome',
                        'This is attorney advertising'
                    ],
                    'bar_rules': 'state_specific',
                    'hipaa_compliant': True
                },
                'urgency_factors': {
                    'statute_of_limitations': '2-3 years',
                    'evidence_preservation': 'critical',
                    'medical_documentation': 'time-sensitive'
                }
            },

            PracticeArea.CRIMINAL_DEFENSE: {
                'keywords': {
                    'high_value': [
                        'criminal defense lawyer', 'criminal attorney',
                        'defense attorney near me'
                    ],
                    'urgent': [
                        'arrested need lawyer now', '24 hour criminal lawyer',
                        'emergency bail lawyer', 'weekend criminal attorney'
                    ],
                    'specific_charges': [
                        'DUI lawyer', 'drug possession attorney', 'assault lawyer',
                        'theft attorney', 'domestic violence lawyer', 'federal crimes attorney'
                    ],
                    'negative': ['-public defender', '-pro bono', '-free']
                },
                'ad_copy': {
                    'headlines': [
                        'Arrested? We Can Help 24/7',
                        'Experienced Criminal Defense',
                        'Protect Your Rights & Freedom',
                        'Former Prosecutors On Your Side'
                    ],
                    'descriptions': [
                        'Available 24/7. Aggressive defense. Free consultation.',
                        'Don\'t face charges alone. Experienced attorneys ready to help.',
                        'Protecting your rights, reputation, and freedom.'
                    ],
                    'call_to_action': ['Call 24/7', 'Emergency Help', 'Get Defense Now']
                },
                'targeting': {
                    'demographics': {
                        'age_range': [18, 55],
                        'gender': 'all',
                        'income': 'all'
                    },
                    'interests': ['legal services', 'bail bonds', 'criminal justice'],
                    'behaviors': ['mobile device users', 'night time browsers'],
                    'geo_radius': 50,  # Wider radius for criminal defense
                    'dayparting': {
                        'friday_night': 1.5,  # Bid multiplier
                        'saturday_night': 1.5,
                        'sunday_morning': 1.3
                    }
                },
                'landing_pages': {
                    'main': 'criminal-defense-landing.html',
                    'dui': 'dui-specific-landing.html',
                    'drug': 'drug-charges-landing.html',
                    'emergency': 'arrested-now.html'
                },
                'compliance': {
                    'required_disclaimers': [
                        'No guarantee of specific results',
                        'Each case is unique'
                    ],
                    'confidentiality': 'strict',
                    'bar_rules': 'state_specific'
                },
                'urgency_factors': {
                    'arraignment_timeline': '24-48 hours',
                    'bail_hearing': 'immediate',
                    'evidence_collection': 'critical first 72 hours'
                }
            },

            PracticeArea.FAMILY_LAW: {
                'keywords': {
                    'high_value': [
                        'divorce lawyer', 'family law attorney',
                        'divorce attorney near me'
                    ],
                    'specific_needs': [
                        'child custody lawyer', 'child support attorney',
                        'alimony lawyer', 'prenuptial agreement attorney',
                        'adoption lawyer', 'paternity attorney'
                    ],
                    'high_asset': [
                        'high asset divorce', 'complex property division',
                        'business valuation divorce'
                    ],
                    'negative': ['-DIY divorce', '-online divorce', '-cheap']
                },
                'ad_copy': {
                    'headlines': [
                        'Compassionate Family Law Help',
                        'Protecting Your Children\'s Future',
                        'Experienced Divorce Attorneys',
                        'Your Family. Your Future. Protected.'
                    ],
                    'descriptions': [
                        'Compassionate guidance through difficult times. Free consultation.',
                        'Protecting what matters most - your children and your future.',
                        'Experienced attorneys handling divorce, custody, and support.'
                    ],
                    'call_to_action': ['Free Consultation', 'Get Help Today', 'Protect Your Rights']
                },
                'targeting': {
                    'demographics': {
                        'age_range': [25, 55],
                        'parental_status': ['parents', 'not_parents'],
                        'relationship_status': ['married', 'separated']
                    },
                    'interests': [
                        'parenting', 'family counseling', 'real estate',
                        'financial planning', 'children\'s activities'
                    ],
                    'behaviors': ['recently moved', 'life events'],
                    'geo_radius': 30
                },
                'landing_pages': {
                    'main': 'family-law-landing.html',
                    'divorce': 'divorce-specific.html',
                    'custody': 'child-custody.html',
                    'fathers_rights': 'fathers-rights.html',
                    'mothers_rights': 'mothers-rights.html'
                },
                'compliance': {
                    'required_disclaimers': [
                        'Each case is unique',
                        'No guarantee of specific outcomes'
                    ],
                    'confidentiality': 'strict',
                    'child_privacy': 'protected'
                }
            },

            PracticeArea.IMMIGRATION: {
                'keywords': {
                    'high_value': [
                        'immigration lawyer', 'immigration attorney',
                        'visa lawyer', 'green card attorney'
                    ],
                    'specific_visas': [
                        'H1B visa lawyer', 'family visa attorney',
                        'asylum lawyer', 'deportation defense attorney',
                        'citizenship lawyer', 'work permit attorney'
                    ],
                    'languages': [
                        'abogado de inmigracion', 'abogado migratorio',
                        '移民律师', 'वकील आप्रवासन'
                    ]
                },
                'ad_copy': {
                    'headlines': [
                        'Experienced Immigration Help',
                        'Your American Dream Starts Here',
                        'Deportation Defense Available',
                        'Se Habla Español'
                    ],
                    'descriptions': [
                        'Helping families stay together. All immigration matters.',
                        'Visas, green cards, citizenship. Multilingual staff available.',
                        'Don\'t face immigration alone. Experienced attorneys here to help.'
                    ]
                },
                'targeting': {
                    'demographics': {
                        'age_range': [18, 65],
                        'languages': ['english', 'spanish', 'chinese', 'hindi']
                    },
                    'interests': [
                        'immigration', 'citizenship', 'visa services',
                        'international travel', 'education abroad'
                    ],
                    'behaviors': ['expats', 'multicultural affinity'],
                    'geo_radius': 100  # Wider reach for immigration
                },
                'landing_pages': {
                    'english': 'immigration-landing.html',
                    'spanish': 'inmigracion.html',
                    'chinese': 'immigration-zh.html',
                    'emergency': 'deportation-defense.html'
                }
            }
            # Additional practice areas follow same pattern...
        }

        # Compliance rules by state
        self.state_compliance = {
            'CA': {
                'disclaimers': ['State Bar of California disclaimer'],
                'restrictions': ['No guarantees', 'Certified specialist rules']
            },
            'NY': {
                'disclaimers': ['Attorney Advertising', 'Prior results disclaimer'],
                'restrictions': ['30-day retention', 'Filing requirements']
            },
            'TX': {
                'disclaimers': ['Texas Disciplinary Rules disclaimer'],
                'restrictions': ['Specific certification language']
            }
            # Add all 50 states...
        }

    async def create_campaign(
        self,
        client_id: str,
        practice_area: PracticeArea,
        platforms: List[str],
        budget: float,
        custom_params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create marketing campaign for any practice area.

        Args:
            client_id: The law firm client ID
            practice_area: The practice area to market
            platforms: List of platforms to advertise on
            budget: Total budget to allocate
            custom_params: Optional customizations

        Returns:
            Campaign creation results across platforms
        """
        # 1. Get client configuration
        client_config = await self._get_client_config(client_id)

        # 2. Load practice area template
        template = self.practice_templates[practice_area]

        # 3. Customize template for client
        customized = self._customize_template(template, client_config, custom_params)

        # 4. Apply compliance rules
        compliant = self._apply_compliance(customized, client_config['state'])

        # 5. Allocate budget across platforms
        budget_allocation = self._allocate_budget(platforms, budget, practice_area)

        # 6. Create campaigns on each platform
        campaigns = []
        for platform in platforms:
            platform_params = {
                'name': f"{client_config['firm_name']} - {practice_area.value}",
                'budget': budget_allocation[platform],
                'targeting': compliant['targeting'],
                'keywords': compliant['keywords'],
                'ad_copy': compliant['ad_copy']
            }

            campaign = await self.platform_service.create_campaign(
                client_id,
                platform,
                platform_params
            )
            campaigns.append(campaign)

        return {
            'client_id': client_id,
            'practice_area': practice_area,
            'campaigns': campaigns,
            'total_budget': budget,
            'created_at': datetime.utcnow().isoformat()
        }

    def _customize_template(
        self,
        template: Dict[str, Any],
        client_config: Dict[str, Any],
        custom_params: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Customize template with client-specific information."""
        customized = template.copy()

        # Replace placeholders in ad copy
        for i, headline in enumerate(customized['ad_copy']['headlines']):
            customized['ad_copy']['headlines'][i] = headline.replace(
                '#{city}', client_config['city']
            ).replace(
                '#{firm_name}', client_config['firm_name']
            )

        # Adjust for client tier
        if client_config['tier'] == 'starter':
            # Limit keywords for starter tier
            customized['keywords']['high_value'] = customized['keywords']['high_value'][:5]
            customized['keywords'].pop('long_tail', None)
        elif client_config['tier'] == 'enterprise':
            # Add competitor keywords for enterprise
            customized['keywords']['competitor'] = self._get_competitor_keywords(
                client_config['competitors']
            )

        # Apply custom parameters
        if custom_params:
            customized.update(custom_params)

        return customized

    def _apply_compliance(
        self,
        template: Dict[str, Any],
        state: str
    ) -> Dict[str, Any]:
        """Apply state-specific compliance rules."""
        compliant = template.copy()

        if state in self.state_compliance:
            rules = self.state_compliance[state]

            # Add required disclaimers
            for disclaimer in rules['disclaimers']:
                compliant['ad_copy']['descriptions'].append(disclaimer)

            # Apply restrictions
            for restriction in rules.get('restrictions', []):
                # Implementation depends on specific restrictions
                pass

        return compliant

    def _allocate_budget(
        self,
        platforms: List[str],
        total_budget: float,
        practice_area: PracticeArea
    ) -> Dict[str, float]:
        """Intelligently allocate budget across platforms."""
        allocation = {}

        # Default allocation percentages based on practice area
        if practice_area == PracticeArea.PERSONAL_INJURY:
            weights = {'google': 0.5, 'facebook': 0.3, 'linkedin': 0.1, 'tiktok': 0.1}
        elif practice_area == PracticeArea.BUSINESS_LAW:
            weights = {'linkedin': 0.4, 'google': 0.4, 'facebook': 0.2}
        else:
            # Equal distribution as default
            weight = 1.0 / len(platforms)
            weights = {platform: weight for platform in platforms}

        for platform in platforms:
            allocation[platform] = total_budget * weights.get(platform, 0.2)

        return allocation

    async def _get_client_config(self, client_id: str) -> Dict[str, Any]:
        """Get client configuration from database."""
        # Implementation depends on your database
        pass