"""Internationalization and Localization Service.

Comprehensive localization infrastructure supporting multi-language,
multi-currency, and multi-cultural adaptations for global markets.
"""

import asyncio
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Union
import re

from babel import Locale, dates, numbers
from babel.support import Translations
import pycountry

from ..core.metrics import MetricsCollector

logger = logging.getLogger(__name__)


class SupportedLanguage(Enum):
    """Supported languages for localization."""

    ENGLISH = "en"
    FRENCH = "fr"
    SPANISH = "es"
    GERMAN = "de"
    ITALIAN = "it"
    DUTCH = "nl"
    POLISH = "pl"
    PORTUGUESE = "pt"
    MANDARIN = "zh"
    JAPANESE = "ja"
    KOREAN = "ko"
    WELSH = "cy"
    SCOTTISH_GAELIC = "gd"


class SupportedCurrency(Enum):
    """Supported currencies for financial localization."""

    USD = "USD"  # United States Dollar
    CAD = "CAD"  # Canadian Dollar
    GBP = "GBP"  # British Pound Sterling
    EUR = "EUR"  # Euro
    AUD = "AUD"  # Australian Dollar
    NZD = "NZD"  # New Zealand Dollar
    SGD = "SGD"  # Singapore Dollar
    JPY = "JPY"  # Japanese Yen
    CHF = "CHF"  # Swiss Franc
    SEK = "SEK"  # Swedish Krona
    NOK = "NOK"  # Norwegian Krone
    DKK = "DKK"  # Danish Krone


class LocalizationContext(Enum):
    """Contexts for localized content."""

    LEGAL_TERMS = "legal_terms"
    MARKETING_CONTENT = "marketing_content"
    USER_INTERFACE = "user_interface"
    DOCUMENTATION = "documentation"
    CUSTOMER_SUPPORT = "customer_support"
    COMPLIANCE_TEXT = "compliance_text"
    PROFESSIONAL_COMMUNICATIONS = "professional_communications"
    FINANCIAL_TERMS = "financial_terms"


@dataclass
class LocaleConfiguration:
    """Configuration for a specific locale."""

    locale_code: str
    language: SupportedLanguage
    country_code: str
    currency: SupportedCurrency
    date_format: str
    time_format: str
    number_format: str
    address_format: str
    phone_format: str
    legal_date_format: str
    business_hours_format: str
    cultural_preferences: Dict[str, Any]
    legal_requirements: Dict[str, Any]
    market_specific_terms: Dict[str, str]


@dataclass
class TranslationRequest:
    """Request for content translation."""

    content_id: str
    source_language: SupportedLanguage
    target_language: SupportedLanguage
    content_text: str
    context: LocalizationContext
    priority: str  # "low", "medium", "high", "urgent"
    legal_review_required: bool
    cultural_adaptation_needed: bool
    technical_terminology: bool
    deadline: Optional[datetime]


@dataclass
class TranslationResult:
    """Result of content translation."""

    request_id: str
    translated_text: str
    confidence_score: float
    quality_rating: str
    reviewer: str
    review_date: datetime
    cultural_adaptations: List[str]
    legal_compliance_notes: List[str]
    alternative_translations: List[str]
    glossary_terms_used: List[str]


class InternationalizationLocalizationService:
    """Service for managing internationalization and localization."""

    def __init__(self):
        self.metrics = MetricsCollector()
        self.locale_configurations: Dict[str, LocaleConfiguration] = {}
        self.translations_cache: Dict[str, Dict[str, str]] = {}
        self.glossary: Dict[str, Dict[str, str]] = {}
        self.cultural_guidelines: Dict[str, Dict[str, Any]] = {}
        self._initialize_locales()
        self._initialize_glossary()
        self._initialize_cultural_guidelines()

    def _initialize_locales(self):
        """Initialize locale configurations for supported markets."""
        
        # Canada - English
        self.locale_configurations["en-CA"] = LocaleConfiguration(
            locale_code="en-CA",
            language=SupportedLanguage.ENGLISH,
            country_code="CA",
            currency=SupportedCurrency.CAD,
            date_format="YYYY-MM-DD",
            time_format="HH:mm",
            number_format="1,234,567.89",
            address_format="street\ncity, province postal_code\ncanada",
            phone_format="+1 (XXX) XXX-XXXX",
            legal_date_format="DD/MM/YYYY",
            business_hours_format="9:00 AM - 5:00 PM EST",
            cultural_preferences={
                "formality_level": "medium",
                "communication_style": "direct_but_polite",
                "business_culture": "relationship_focused",
                "time_orientation": "punctual",
                "hierarchy_respect": "moderate"
            },
            legal_requirements={
                "bilingual_content": "federal_services_quebec",
                "privacy_disclaimers": "pipeda_compliant",
                "professional_disclaimers": "provincial_law_society",
                "accessibility": "aoda_wcag_compliant"
            },
            market_specific_terms={
                "lawyer": "lawyer/avocat",
                "law_firm": "law firm/cabinet d'avocats",
                "legal_services": "legal services/services juridiques"
            }
        )

        # Canada - French
        self.locale_configurations["fr-CA"] = LocaleConfiguration(
            locale_code="fr-CA",
            language=SupportedLanguage.FRENCH,
            country_code="CA",
            currency=SupportedCurrency.CAD,
            date_format="YYYY-MM-DD",
            time_format="HH:mm",
            number_format="1 234 567,89",
            address_format="rue\nville, province code_postal\ncanada",
            phone_format="+1 (XXX) XXX-XXXX",
            legal_date_format="DD/MM/YYYY",
            business_hours_format="9 h 00 - 17 h 00 HNE",
            cultural_preferences={
                "formality_level": "high",
                "communication_style": "formal_respectful",
                "business_culture": "relationship_focused",
                "time_orientation": "punctual",
                "hierarchy_respect": "high"
            },
            legal_requirements={
                "language_protection": "bill_96_compliant",
                "privacy_disclaimers": "pipeda_compliant_french",
                "professional_disclaimers": "barreau_du_quebec",
                "accessibility": "sgqri_508_compliant"
            },
            market_specific_terms={
                "lawyer": "avocat",
                "law_firm": "cabinet d'avocats",
                "legal_services": "services juridiques"
            }
        )

        # United Kingdom
        self.locale_configurations["en-GB"] = LocaleConfiguration(
            locale_code="en-GB",
            language=SupportedLanguage.ENGLISH,
            country_code="GB",
            currency=SupportedCurrency.GBP,
            date_format="DD/MM/YYYY",
            time_format="HH:mm",
            number_format="1,234,567.89",
            address_format="building_number street\ntown\ncounty postcode\nengland/scotland/wales/ni",
            phone_format="+44 XXXX XXX XXX",
            legal_date_format="DD/MM/YYYY",
            business_hours_format="9:00-17:30 GMT",
            cultural_preferences={
                "formality_level": "high",
                "communication_style": "formal_understated",
                "business_culture": "traditional_hierarchical",
                "time_orientation": "very_punctual",
                "hierarchy_respect": "high"
            },
            legal_requirements={
                "regulatory_disclaimers": "sra_compliant",
                "privacy_disclaimers": "uk_gdpr_compliant",
                "professional_disclaimers": "sra_authorization_required",
                "accessibility": "wcag_2_1_aa_compliant"
            },
            market_specific_terms={
                "lawyer": "solicitor",
                "attorney": "barrister",
                "law_firm": "law firm/chambers",
                "legal_services": "legal services"
            }
        )

        # Germany (EU example)
        self.locale_configurations["de-DE"] = LocaleConfiguration(
            locale_code="de-DE",
            language=SupportedLanguage.GERMAN,
            country_code="DE",
            currency=SupportedCurrency.EUR,
            date_format="DD.MM.YYYY",
            time_format="HH:mm",
            number_format="1.234.567,89",
            address_format="straße hausnummer\npostleitzahl stadt\ndeutschland",
            phone_format="+49 XXX XXXXXXX",
            legal_date_format="DD.MM.YYYY",
            business_hours_format="9:00-17:00 CET",
            cultural_preferences={
                "formality_level": "very_high",
                "communication_style": "direct_formal",
                "business_culture": "process_oriented_hierarchical",
                "time_orientation": "extremely_punctual",
                "hierarchy_respect": "very_high"
            },
            legal_requirements={
                "privacy_disclaimers": "dsgvo_compliant",
                "professional_disclaimers": "rak_approved",
                "data_protection": "bdsg_compliant",
                "accessibility": "bitv_2_0_compliant"
            },
            market_specific_terms={
                "lawyer": "Rechtsanwalt/Rechtsanwältin",
                "law_firm": "Kanzlei/Anwaltskanzlei",
                "legal_services": "Rechtsdienstleistungen"
            }
        )

        # Australia
        self.locale_configurations["en-AU"] = LocaleConfiguration(
            locale_code="en-AU",
            language=SupportedLanguage.ENGLISH,
            country_code="AU",
            currency=SupportedCurrency.AUD,
            date_format="DD/MM/YYYY",
            time_format="HH:mm",
            number_format="1,234,567.89",
            address_format="unit/number street\nsuburb state postcode\naustralia",
            phone_format="+61 X XXXX XXXX",
            legal_date_format="DD/MM/YYYY",
            business_hours_format="9:00-17:00 AEST/AWST",
            cultural_preferences={
                "formality_level": "medium",
                "communication_style": "direct_friendly",
                "business_culture": "egalitarian_relationship_focused",
                "time_orientation": "punctual_flexible",
                "hierarchy_respect": "low_to_medium"
            },
            legal_requirements={
                "privacy_disclaimers": "privacy_act_1988_compliant",
                "professional_disclaimers": "law_institute_approved",
                "consumer_protection": "acl_compliant",
                "accessibility": "dda_wcag_2_1_compliant"
            },
            market_specific_terms={
                "lawyer": "solicitor",
                "attorney": "barrister",
                "law_firm": "law firm",
                "legal_services": "legal services"
            }
        )

    def _initialize_glossary(self):
        """Initialize legal and technical term glossary."""
        
        self.glossary = {
            "legal_terms": {
                "en": {
                    "attorney_client_privilege": "attorney-client privilege",
                    "conflict_of_interest": "conflict of interest",
                    "professional_liability": "professional liability",
                    "retainer_agreement": "retainer agreement",
                    "contingency_fee": "contingency fee",
                    "statute_of_limitations": "statute of limitations",
                    "due_diligence": "due diligence",
                    "litigation": "litigation",
                    "settlement": "settlement",
                    "discovery": "discovery"
                },
                "fr": {
                    "attorney_client_privilege": "privilège avocat-client",
                    "conflict_of_interest": "conflit d'intérêts",
                    "professional_liability": "responsabilité professionnelle",
                    "retainer_agreement": "convention d'honoraires",
                    "contingency_fee": "honoraires conditionnels",
                    "statute_of_limitations": "délai de prescription",
                    "due_diligence": "diligence raisonnable",
                    "litigation": "litige",
                    "settlement": "règlement",
                    "discovery": "communication préalable"
                },
                "de": {
                    "attorney_client_privilege": "Mandantengeheimnis",
                    "conflict_of_interest": "Interessenkonflikt",
                    "professional_liability": "Berufshaftung",
                    "retainer_agreement": "Mandatsvereinbarung",
                    "contingency_fee": "Erfolgshonorare",
                    "statute_of_limitations": "Verjährungsfrist",
                    "due_diligence": "Sorgfaltspflicht",
                    "litigation": "Rechtsstreit",
                    "settlement": "Vergleich",
                    "discovery": "Beweisaufnahme"
                },
                "es": {
                    "attorney_client_privilege": "privilegio abogado-cliente",
                    "conflict_of_interest": "conflicto de intereses",
                    "professional_liability": "responsabilidad profesional",
                    "retainer_agreement": "acuerdo de honorarios",
                    "contingency_fee": "honorarios contingentes",
                    "statute_of_limitations": "estatuto de limitaciones",
                    "due_diligence": "debida diligencia",
                    "litigation": "litigio",
                    "settlement": "acuerdo",
                    "discovery": "descubrimiento"
                }
            },
            "technical_terms": {
                "en": {
                    "case_management": "case management",
                    "document_automation": "document automation",
                    "client_portal": "client portal",
                    "time_tracking": "time tracking",
                    "billing_automation": "billing automation",
                    "compliance_monitoring": "compliance monitoring",
                    "data_analytics": "data analytics",
                    "workflow_optimization": "workflow optimization"
                },
                "fr": {
                    "case_management": "gestion de dossiers",
                    "document_automation": "automatisation documentaire",
                    "client_portal": "portail client",
                    "time_tracking": "suivi du temps",
                    "billing_automation": "facturation automatisée",
                    "compliance_monitoring": "surveillance de la conformité",
                    "data_analytics": "analytique de données",
                    "workflow_optimization": "optimisation des flux de travail"
                },
                "de": {
                    "case_management": "Fallverwaltung",
                    "document_automation": "Dokumentenautomatisierung",
                    "client_portal": "Mandantenportal",
                    "time_tracking": "Zeiterfassung",
                    "billing_automation": "Abrechnungsautomatisierung",
                    "compliance_monitoring": "Compliance-Überwachung",
                    "data_analytics": "Datenanalytik",
                    "workflow_optimization": "Workflow-Optimierung"
                }
            }
        }

    def _initialize_cultural_guidelines(self):
        """Initialize cultural adaptation guidelines."""
        
        self.cultural_guidelines = {
            "communication_styles": {
                "direct": {
                    "characteristics": ["straightforward", "explicit", "clear"],
                    "suitable_for": ["US", "DE", "NL", "AU"],
                    "adaptations": ["use_clear_language", "avoid_ambiguity", "be_specific"]
                },
                "indirect": {
                    "characteristics": ["subtle", "contextual", "diplomatic"],
                    "suitable_for": ["JP", "KR", "TH", "ID"],
                    "adaptations": ["use_respectful_language", "provide_context", "allow_face_saving"]
                },
                "formal": {
                    "characteristics": ["respectful", "hierarchical", "traditional"],
                    "suitable_for": ["DE", "JP", "FR", "GB"],
                    "adaptations": ["use_titles", "formal_address", "professional_tone"]
                }
            },
            "visual_design": {
                "color_preferences": {
                    "western": ["blue", "white", "gray", "green"],
                    "eastern": ["red", "gold", "blue", "white"],
                    "avoid_combinations": {
                        "red_green": ["color_blind_accessibility"],
                        "white_black": ["some_cultures_funeral_colors"]
                    }
                },
                "layout_preferences": {
                    "left_to_right": ["en", "fr", "de", "es", "it"],
                    "right_to_left": ["ar", "he", "fa"],
                    "top_to_bottom": ["zh", "ja", "ko"]
                }
            },
            "business_etiquette": {
                "meeting_culture": {
                    "punctuality_critical": ["DE", "CH", "JP", "GB"],
                    "relationship_first": ["CA", "AU", "FR", "ES"],
                    "hierarchy_respect": ["DE", "JP", "KR", "FR"]
                },
                "decision_making": {
                    "consensus_based": ["DE", "JP", "NL"],
                    "individual_authority": ["US", "AU", "GB"],
                    "relationship_influenced": ["CA", "FR", "ES", "IT"]
                }
            }
        }

    async def get_locale_configuration(self, locale_code: str) -> LocaleConfiguration:
        """Get configuration for a specific locale."""
        
        if locale_code not in self.locale_configurations:
            raise ValueError(f"Locale {locale_code} not supported")
        
        await self.metrics.track_event("locale_configuration_requested", {
            "locale_code": locale_code
        })
        
        return self.locale_configurations[locale_code]

    async def translate_content(
        self, 
        content: str,
        source_language: SupportedLanguage,
        target_language: SupportedLanguage,
        context: LocalizationContext,
        legal_review: bool = True
    ) -> TranslationResult:
        """Translate content with legal and cultural adaptation."""
        
        request_id = f"trans_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{target_language.value}"
        
        # Check cache first
        cache_key = f"{content}_{source_language.value}_{target_language.value}_{context.value}"
        if cache_key in self.translations_cache:
            cached_translation = self.translations_cache[cache_key]
            
            return TranslationResult(
                request_id=request_id,
                translated_text=cached_translation["text"],
                confidence_score=cached_translation["confidence"],
                quality_rating=cached_translation["quality"],
                reviewer="cache",
                review_date=datetime.now(timezone.utc),
                cultural_adaptations=cached_translation.get("adaptations", []),
                legal_compliance_notes=cached_translation.get("legal_notes", []),
                alternative_translations=cached_translation.get("alternatives", []),
                glossary_terms_used=cached_translation.get("glossary_terms", [])
            )
        
        # Perform translation (simplified - in reality would use professional translation services)
        translated_text = await self._perform_translation(
            content, source_language, target_language, context
        )
        
        # Apply cultural adaptations
        culturally_adapted_text, adaptations = await self._apply_cultural_adaptations(
            translated_text, target_language, context
        )
        
        # Apply legal compliance checks
        legally_compliant_text, legal_notes = await self._apply_legal_compliance(
            culturally_adapted_text, target_language, context
        )
        
        # Apply glossary terms
        final_text, glossary_terms = await self._apply_glossary_terms(
            legally_compliant_text, target_language, context
        )
        
        # Quality assessment
        quality_rating = await self._assess_translation_quality(
            content, final_text, source_language, target_language
        )
        
        result = TranslationResult(
            request_id=request_id,
            translated_text=final_text,
            confidence_score=85.0,  # Simplified
            quality_rating=quality_rating,
            reviewer="automated_system",
            review_date=datetime.now(timezone.utc),
            cultural_adaptations=adaptations,
            legal_compliance_notes=legal_notes,
            alternative_translations=await self._generate_alternatives(content, target_language),
            glossary_terms_used=glossary_terms
        )
        
        # Cache the result
        self.translations_cache[cache_key] = {
            "text": final_text,
            "confidence": result.confidence_score,
            "quality": result.quality_rating,
            "adaptations": result.cultural_adaptations,
            "legal_notes": result.legal_compliance_notes,
            "alternatives": result.alternative_translations,
            "glossary_terms": result.glossary_terms_used
        }
        
        await self.metrics.track_event("content_translated", {
            "source_language": source_language.value,
            "target_language": target_language.value,
            "context": context.value,
            "content_length": len(content),
            "quality_rating": quality_rating
        })
        
        return result

    async def _perform_translation(
        self,
        content: str,
        source_language: SupportedLanguage,
        target_language: SupportedLanguage,
        context: LocalizationContext
    ) -> str:
        """Perform the core translation (placeholder for real translation service)."""
        
        # This would integrate with professional translation services like:
        # - Google Cloud Translation API
        # - Microsoft Translator
        # - DeepL API
        # - Professional human translators for legal content
        
        # For demo purposes, return content with language indicator
        if target_language == SupportedLanguage.FRENCH:
            return f"[FR] {content}"
        elif target_language == SupportedLanguage.GERMAN:
            return f"[DE] {content}"
        elif target_language == SupportedLanguage.SPANISH:
            return f"[ES] {content}"
        else:
            return content

    async def _apply_cultural_adaptations(
        self,
        text: str,
        target_language: SupportedLanguage,
        context: LocalizationContext
    ) -> tuple[str, List[str]]:
        """Apply cultural adaptations to translated text."""
        
        adaptations = []
        adapted_text = text
        
        # Get target locale info (simplified)
        target_locale = None
        for locale_code, config in self.locale_configurations.items():
            if config.language == target_language:
                target_locale = config
                break
        
        if not target_locale:
            return adapted_text, adaptations
        
        # Apply formality level adjustments
        if target_locale.cultural_preferences["formality_level"] == "very_high":
            if "you" in adapted_text.lower():
                adapted_text = re.sub(r'\byou\b', "Sie", adapted_text, flags=re.IGNORECASE)
                adaptations.append("Applied formal address (Sie instead of du)")
        
        # Apply communication style adaptations
        comm_style = target_locale.cultural_preferences["communication_style"]
        if "direct" in comm_style and context == LocalizationContext.MARKETING_CONTENT:
            # Make content more direct and clear
            adapted_text = adapted_text.replace("might be able to", "can")
            adapted_text = adapted_text.replace("perhaps", "")
            adaptations.append("Made language more direct and clear")
        
        elif "formal" in comm_style:
            # Add more formal language structures
            adapted_text = adapted_text.replace("Hi", "Dear")
            adapted_text = adapted_text.replace("Thanks", "Thank you")
            adaptations.append("Applied more formal language structures")
        
        return adapted_text, adaptations

    async def _apply_legal_compliance(
        self,
        text: str,
        target_language: SupportedLanguage,
        context: LocalizationContext
    ) -> tuple[str, List[str]]:
        """Apply legal compliance requirements to translated text."""
        
        legal_notes = []
        compliant_text = text
        
        # Get target locale legal requirements
        target_locale = None
        for locale_code, config in self.locale_configurations.items():
            if config.language == target_language:
                target_locale = config
                break
        
        if not target_locale:
            return compliant_text, legal_notes
        
        # Add required disclaimers
        if context in [LocalizationContext.LEGAL_TERMS, LocalizationContext.MARKETING_CONTENT]:
            legal_req = target_locale.legal_requirements
            
            if "privacy_disclaimers" in legal_req:
                if "gdpr" in legal_req["privacy_disclaimers"]:
                    disclaimer = "\n\nThis communication complies with GDPR requirements for data protection."
                    compliant_text += disclaimer
                    legal_notes.append("Added GDPR compliance disclaimer")
                
                elif "pipeda" in legal_req["privacy_disclaimers"]:
                    disclaimer = "\n\nThis communication complies with PIPEDA requirements for personal information protection."
                    compliant_text += disclaimer
                    legal_notes.append("Added PIPEDA compliance disclaimer")
            
            if "professional_disclaimers" in legal_req:
                if "sra" in legal_req["professional_disclaimers"]:
                    disclaimer = "\n\nAuthorized and regulated by the Solicitors Regulation Authority."
                    compliant_text += disclaimer
                    legal_notes.append("Added SRA authorization disclaimer")
                
                elif "provincial_law_society" in legal_req["professional_disclaimers"]:
                    disclaimer = "\n\nLegal services provided by licensed professionals under provincial law society regulations."
                    compliant_text += disclaimer
                    legal_notes.append("Added provincial law society disclaimer")
        
        return compliant_text, legal_notes

    async def _apply_glossary_terms(
        self,
        text: str,
        target_language: SupportedLanguage,
        context: LocalizationContext
    ) -> tuple[str, List[str]]:
        """Apply glossary terms for consistency."""
        
        glossary_terms_used = []
        processed_text = text
        
        # Get appropriate glossary based on context
        if context in [LocalizationContext.LEGAL_TERMS, LocalizationContext.COMPLIANCE_TEXT]:
            glossary_category = "legal_terms"
        else:
            glossary_category = "technical_terms"
        
        if glossary_category in self.glossary:
            target_glossary = self.glossary[glossary_category].get(target_language.value, {})
            
            for english_term, localized_term in target_glossary.items():
                if english_term in processed_text.lower():
                    processed_text = re.sub(
                        f"\\b{re.escape(english_term)}\\b",
                        localized_term,
                        processed_text,
                        flags=re.IGNORECASE
                    )
                    glossary_terms_used.append(f"{english_term} -> {localized_term}")
        
        return processed_text, glossary_terms_used

    async def _assess_translation_quality(
        self,
        source_text: str,
        translated_text: str,
        source_language: SupportedLanguage,
        target_language: SupportedLanguage
    ) -> str:
        """Assess translation quality."""
        
        # Simplified quality assessment
        if len(translated_text) == 0:
            return "poor"
        
        length_ratio = len(translated_text) / len(source_text)
        
        if 0.5 <= length_ratio <= 2.0:
            return "excellent"
        elif 0.3 <= length_ratio <= 3.0:
            return "good"
        elif 0.1 <= length_ratio <= 5.0:
            return "fair"
        else:
            return "poor"

    async def _generate_alternatives(
        self,
        source_text: str,
        target_language: SupportedLanguage
    ) -> List[str]:
        """Generate alternative translations."""
        
        # Simplified alternative generation
        return [
            f"Alternative 1: {source_text} [{target_language.value}]",
            f"Alternative 2: {source_text} [{target_language.value}]"
        ]

    async def format_currency(
        self,
        amount: float,
        currency: SupportedCurrency,
        locale_code: str
    ) -> str:
        """Format currency for specific locale."""
        
        locale_config = await self.get_locale_configuration(locale_code)
        
        try:
            # Use babel for proper currency formatting
            locale = Locale.parse(locale_code)
            formatted = numbers.format_currency(amount, currency.value, locale=locale)
            
            await self.metrics.track_event("currency_formatted", {
                "amount": amount,
                "currency": currency.value,
                "locale": locale_code
            })
            
            return formatted
        except Exception as e:
            logger.error(f"Currency formatting error: {e}")
            # Fallback formatting
            return f"{currency.value} {amount:,.2f}"

    async def format_date(
        self,
        date_obj: datetime,
        locale_code: str,
        format_type: str = "medium"
    ) -> str:
        """Format date for specific locale."""
        
        try:
            locale = Locale.parse(locale_code)
            
            if format_type == "legal":
                # Use legal date format from locale config
                config = await self.get_locale_configuration(locale_code)
                format_pattern = config.legal_date_format
                return date_obj.strftime(format_pattern.replace("YYYY", "%Y").replace("MM", "%m").replace("DD", "%d"))
            else:
                formatted = dates.format_date(date_obj, format=format_type, locale=locale)
                return formatted
        except Exception as e:
            logger.error(f"Date formatting error: {e}")
            return date_obj.strftime("%Y-%m-%d")

    async def format_phone_number(
        self,
        phone_number: str,
        locale_code: str
    ) -> str:
        """Format phone number for specific locale."""
        
        config = await self.get_locale_configuration(locale_code)
        phone_format = config.phone_format
        
        # Simple phone formatting (would use proper phone formatting library in production)
        digits = re.sub(r'\D', '', phone_number)
        
        if locale_code.startswith("en-CA") or locale_code.startswith("en-US"):
            if len(digits) == 10:
                return f"+1 ({digits[:3]}) {digits[3:6]}-{digits[6:]}"
            elif len(digits) == 11 and digits.startswith("1"):
                return f"+{digits[0]} ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        elif locale_code.startswith("en-GB"):
            if len(digits) >= 10:
                return f"+44 {digits[-10:-6]} {digits[-6:-3]} {digits[-3:]}"
        elif locale_code.startswith("de-DE"):
            if len(digits) >= 10:
                return f"+49 {digits[-10:-7]} {digits[-7:]}"
        elif locale_code.startswith("en-AU"):
            if len(digits) >= 9:
                return f"+61 {digits[-9]} {digits[-8:-4]} {digits[-4:]}"
        
        return phone_number

    async def format_address(
        self,
        address_components: Dict[str, str],
        locale_code: str
    ) -> str:
        """Format address for specific locale."""
        
        config = await self.get_locale_configuration(locale_code)
        address_format = config.address_format
        
        # Simple address formatting
        formatted_parts = []
        
        if locale_code.startswith("en-CA"):
            formatted_parts = [
                address_components.get("street", ""),
                f"{address_components.get('city', '')}, {address_components.get('province', '')} {address_components.get('postal_code', '')}",
                "Canada"
            ]
        elif locale_code.startswith("en-GB"):
            formatted_parts = [
                f"{address_components.get('building_number', '')} {address_components.get('street', '')}",
                address_components.get("town", ""),
                address_components.get("county", ""),
                address_components.get("postcode", ""),
                address_components.get("country", "United Kingdom")
            ]
        elif locale_code.startswith("de-DE"):
            formatted_parts = [
                f"{address_components.get('street', '')} {address_components.get('house_number', '')}",
                f"{address_components.get('postal_code', '')} {address_components.get('city', '')}",
                "Deutschland"
            ]
        elif locale_code.startswith("en-AU"):
            formatted_parts = [
                f"{address_components.get('unit', '')}/{address_components.get('number', '')} {address_components.get('street', '')}",
                f"{address_components.get('suburb', '')} {address_components.get('state', '')} {address_components.get('postcode', '')}",
                "Australia"
            ]
        
        return "\n".join(part for part in formatted_parts if part.strip())

    async def get_cultural_guidelines(self, locale_code: str) -> Dict[str, Any]:
        """Get cultural guidelines for a specific locale."""
        
        config = await self.get_locale_configuration(locale_code)
        country_code = config.country_code
        
        guidelines = {
            "cultural_preferences": config.cultural_preferences,
            "communication_style": self._get_communication_style_guide(config),
            "visual_design": self._get_visual_design_guide(config),
            "business_etiquette": self._get_business_etiquette_guide(config),
            "content_adaptation": self._get_content_adaptation_guide(config)
        }
        
        return guidelines

    def _get_communication_style_guide(self, config: LocaleConfiguration) -> Dict[str, Any]:
        """Get communication style guide for locale."""
        
        style = config.cultural_preferences["communication_style"]
        
        guides = {
            "direct_but_polite": {
                "tone": "professional_friendly",
                "structure": "clear_organized",
                "language": "straightforward_respectful",
                "examples": ["Thank you for your inquiry", "We can help you with...", "The next steps are..."]
            },
            "formal_respectful": {
                "tone": "highly_professional",
                "structure": "formal_traditional",
                "language": "respectful_hierarchical",
                "examples": ["We would be honored to assist", "Please allow us to propose", "With great respect"]
            },
            "direct_formal": {
                "tone": "authoritative_professional",
                "structure": "logical_systematic",
                "language": "precise_unambiguous",
                "examples": ["The facts are as follows", "We require the following", "This must be completed by"]
            }
        }
        
        return guides.get(style, guides["direct_but_polite"])

    def _get_visual_design_guide(self, config: LocaleConfiguration) -> Dict[str, Any]:
        """Get visual design guidelines for locale."""
        
        return {
            "color_preferences": ["blue", "white", "gray", "professional_tones"],
            "layout_direction": "left_to_right" if config.language in [SupportedLanguage.ENGLISH, SupportedLanguage.FRENCH, SupportedLanguage.GERMAN] else "locale_specific",
            "typography": {
                "font_family": "professional_sans_serif",
                "font_size": "readable_accessible",
                "line_height": "comfortable_spacing"
            },
            "imagery": {
                "style": "professional_diverse_inclusive",
                "content": "culturally_appropriate",
                "representation": "local_market_focused"
            }
        }

    def _get_business_etiquette_guide(self, config: LocaleConfiguration) -> Dict[str, Any]:
        """Get business etiquette guidelines for locale."""
        
        return {
            "meeting_culture": {
                "punctuality": config.cultural_preferences["time_orientation"],
                "preparation": "thorough_professional",
                "follow_up": "prompt_detailed"
            },
            "communication_etiquette": {
                "email_tone": config.cultural_preferences["communication_style"],
                "response_time": "within_24_hours",
                "formality_level": config.cultural_preferences["formality_level"]
            },
            "relationship_building": {
                "approach": config.cultural_preferences["business_culture"],
                "trust_factors": ["professional_competence", "reliability", "cultural_sensitivity"],
                "networking": "industry_focused_respectful"
            }
        }

    def _get_content_adaptation_guide(self, config: LocaleConfiguration) -> Dict[str, Any]:
        """Get content adaptation guidelines for locale."""
        
        return {
            "legal_content": {
                "terminology": "jurisdiction_specific",
                "disclaimers": "locally_required",
                "compliance": "full_regulatory_adherence"
            },
            "marketing_content": {
                "messaging": "culturally_resonant",
                "value_propositions": "locally_relevant",
                "call_to_action": "culturally_appropriate"
            },
            "technical_documentation": {
                "language": "clear_precise",
                "examples": "locally_relevant",
                "support": "timezone_appropriate"
            }
        }

    async def validate_localization_completeness(self, locale_code: str) -> Dict[str, Any]:
        """Validate completeness of localization for a locale."""
        
        validation_results = {
            "locale_code": locale_code,
            "validation_date": datetime.now(timezone.utc).isoformat(),
            "overall_completeness": 0.0,
            "component_scores": {},
            "missing_items": [],
            "recommendations": []
        }
        
        # Check locale configuration completeness
        if locale_code in self.locale_configurations:
            config_score = 100.0
            validation_results["component_scores"]["locale_configuration"] = config_score
        else:
            config_score = 0.0
            validation_results["component_scores"]["locale_configuration"] = config_score
            validation_results["missing_items"].append("Locale configuration not found")
        
        # Check glossary completeness
        language = self.locale_configurations.get(locale_code, {}).language if locale_code in self.locale_configurations else None
        if language:
            glossary_coverage = 0
            total_terms = len(self.glossary.get("legal_terms", {}).get("en", {}))
            if total_terms > 0:
                localized_terms = len(self.glossary.get("legal_terms", {}).get(language.value, {}))
                glossary_coverage = (localized_terms / total_terms) * 100
            
            validation_results["component_scores"]["glossary_coverage"] = glossary_coverage
            if glossary_coverage < 80:
                validation_results["missing_items"].append(f"Incomplete glossary translation ({glossary_coverage:.1f}% complete)")
        
        # Check cultural guidelines completeness
        if locale_code in self.locale_configurations:
            cultural_score = 100.0  # Simplified - would check actual completeness
            validation_results["component_scores"]["cultural_guidelines"] = cultural_score
        else:
            cultural_score = 0.0
            validation_results["component_scores"]["cultural_guidelines"] = cultural_score
        
        # Calculate overall completeness
        scores = list(validation_results["component_scores"].values())
        validation_results["overall_completeness"] = sum(scores) / len(scores) if scores else 0.0
        
        # Generate recommendations
        if validation_results["overall_completeness"] < 80:
            validation_results["recommendations"].extend([
                "Complete missing localization components",
                "Engage professional translators for legal terminology",
                "Conduct cultural review with local experts"
            ])
        
        return validation_results

    async def export_localization_package(self, locale_code: str) -> Dict[str, Any]:
        """Export complete localization package for a locale."""
        
        config = await self.get_locale_configuration(locale_code)
        guidelines = await self.get_cultural_guidelines(locale_code)
        validation = await self.validate_localization_completeness(locale_code)
        
        package = {
            "package_info": {
                "locale_code": locale_code,
                "language": config.language.value,
                "country": config.country_code,
                "export_date": datetime.now(timezone.utc).isoformat(),
                "package_version": "1.0.0"
            },
            "locale_configuration": asdict(config),
            "cultural_guidelines": guidelines,
            "glossary_terms": {
                "legal_terms": self.glossary.get("legal_terms", {}).get(config.language.value, {}),
                "technical_terms": self.glossary.get("technical_terms", {}).get(config.language.value, {})
            },
            "validation_report": validation,
            "implementation_notes": {
                "date_formatting": f"Use {config.date_format} for general dates, {config.legal_date_format} for legal documents",
                "currency_formatting": f"Display amounts in {config.currency.value} using locale-appropriate formatting",
                "address_formatting": f"Follow {config.country_code} address conventions",
                "phone_formatting": f"Use {config.phone_format} pattern",
                "business_hours": f"Display as {config.business_hours_format}"
            },
            "compliance_requirements": config.legal_requirements,
            "quality_assurance": {
                "translation_review_required": True,
                "cultural_review_required": True,
                "legal_review_required": True,
                "user_acceptance_testing": True
            }
        }
        
        await self.metrics.track_event("localization_package_exported", {
            "locale_code": locale_code,
            "completeness_score": validation["overall_completeness"]
        })
        
        return package