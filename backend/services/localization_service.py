"""
Localization Service
Multi-language support and internationalization for the platform
"""

import json
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from enum import Enum
import os
from pathlib import Path

from loguru import logger
from babel import Locale, negotiate_locale
from babel.support import Translations
import polib

from core.config import settings
from core.cache import cache_service


class Language(str, Enum):
    """Supported languages"""
    EN = "en"  # English
    ES = "es"  # Spanish
    FR = "fr"  # French
    DE = "de"  # German
    IT = "it"  # Italian
    PT = "pt"  # Portuguese
    NL = "nl"  # Dutch
    JA = "ja"  # Japanese
    ZH = "zh"  # Chinese (Simplified)
    ZH_TW = "zh-tw"  # Chinese (Traditional)
    KO = "ko"  # Korean
    AR = "ar"  # Arabic
    HE = "he"  # Hebrew
    RU = "ru"  # Russian
    PL = "pl"  # Polish
    TR = "tr"  # Turkish
    SV = "sv"  # Swedish
    NO = "no"  # Norwegian
    DA = "da"  # Danish
    FI = "fi"  # Finnish


class LocalizationService:
    """Service for handling multi-language support"""
    
    def __init__(self):
        self.default_language = Language.EN
        self.supported_languages = list(Language)
        self.translations = {}
        self.locale_data = {}
        self._load_translations()
        self._load_locale_data()
    
    def _load_translations(self):
        """Load translation files"""
        # In production, load from translation files
        # For now, initialize with sample translations
        self.translations = {
            Language.EN: {
                # Common
                "common.welcome": "Welcome",
                "common.dashboard": "Dashboard",
                "common.settings": "Settings",
                "common.logout": "Logout",
                "common.save": "Save",
                "common.cancel": "Cancel",
                "common.delete": "Delete",
                "common.edit": "Edit",
                "common.create": "Create",
                "common.search": "Search",
                "common.filter": "Filter",
                "common.export": "Export",
                "common.import": "Import",
                "common.loading": "Loading...",
                "common.error": "Error",
                "common.success": "Success",
                "common.warning": "Warning",
                "common.info": "Information",
                
                # Authentication
                "auth.login": "Login",
                "auth.signup": "Sign Up",
                "auth.email": "Email",
                "auth.password": "Password",
                "auth.forgot_password": "Forgot Password?",
                "auth.reset_password": "Reset Password",
                "auth.two_factor": "Two-Factor Authentication",
                
                # Campaigns
                "campaign.title": "Campaigns",
                "campaign.create": "Create Campaign",
                "campaign.name": "Campaign Name",
                "campaign.status": "Status",
                "campaign.budget": "Budget",
                "campaign.performance": "Performance",
                "campaign.impressions": "Impressions",
                "campaign.clicks": "Clicks",
                "campaign.conversions": "Conversions",
                "campaign.ctr": "Click-Through Rate",
                "campaign.cpc": "Cost Per Click",
                "campaign.roas": "Return on Ad Spend",
                
                # Analytics
                "analytics.overview": "Analytics Overview",
                "analytics.metrics": "Key Metrics",
                "analytics.reports": "Reports",
                "analytics.insights": "AI Insights",
                "analytics.export_data": "Export Data",
                
                # AI Features
                "ai.content_generation": "AI Content Generation",
                "ai.optimization": "AI Optimization",
                "ai.predictions": "AI Predictions",
                "ai.recommendations": "AI Recommendations",
                
                # Errors
                "error.not_found": "Not found",
                "error.unauthorized": "Unauthorized",
                "error.server_error": "Server error",
                "error.validation": "Validation error",
                "error.network": "Network error"
            },
            Language.ES: {
                # Common
                "common.welcome": "Bienvenido",
                "common.dashboard": "Panel de Control",
                "common.settings": "Configuración",
                "common.logout": "Cerrar Sesión",
                "common.save": "Guardar",
                "common.cancel": "Cancelar",
                "common.delete": "Eliminar",
                "common.edit": "Editar",
                "common.create": "Crear",
                "common.search": "Buscar",
                "common.filter": "Filtrar",
                "common.export": "Exportar",
                "common.import": "Importar",
                "common.loading": "Cargando...",
                "common.error": "Error",
                "common.success": "Éxito",
                "common.warning": "Advertencia",
                "common.info": "Información",
                
                # Authentication
                "auth.login": "Iniciar Sesión",
                "auth.signup": "Registrarse",
                "auth.email": "Correo Electrónico",
                "auth.password": "Contraseña",
                "auth.forgot_password": "¿Olvidaste tu Contraseña?",
                "auth.reset_password": "Restablecer Contraseña",
                "auth.two_factor": "Autenticación de Dos Factores",
                
                # Campaigns
                "campaign.title": "Campañas",
                "campaign.create": "Crear Campaña",
                "campaign.name": "Nombre de Campaña",
                "campaign.status": "Estado",
                "campaign.budget": "Presupuesto",
                "campaign.performance": "Rendimiento",
                "campaign.impressions": "Impresiones",
                "campaign.clicks": "Clics",
                "campaign.conversions": "Conversiones",
                "campaign.ctr": "Tasa de Clics",
                "campaign.cpc": "Costo Por Clic",
                "campaign.roas": "Retorno de Inversión Publicitaria",
                
                # Analytics
                "analytics.overview": "Resumen de Análisis",
                "analytics.metrics": "Métricas Clave",
                "analytics.reports": "Informes",
                "analytics.insights": "Perspectivas de IA",
                "analytics.export_data": "Exportar Datos",
                
                # AI Features
                "ai.content_generation": "Generación de Contenido con IA",
                "ai.optimization": "Optimización con IA",
                "ai.predictions": "Predicciones de IA",
                "ai.recommendations": "Recomendaciones de IA",
                
                # Errors
                "error.not_found": "No encontrado",
                "error.unauthorized": "No autorizado",
                "error.server_error": "Error del servidor",
                "error.validation": "Error de validación",
                "error.network": "Error de red"
            },
            Language.FR: {
                # Common
                "common.welcome": "Bienvenue",
                "common.dashboard": "Tableau de Bord",
                "common.settings": "Paramètres",
                "common.logout": "Déconnexion",
                "common.save": "Enregistrer",
                "common.cancel": "Annuler",
                "common.delete": "Supprimer",
                "common.edit": "Modifier",
                "common.create": "Créer",
                "common.search": "Rechercher",
                "common.filter": "Filtrer",
                "common.export": "Exporter",
                "common.import": "Importer",
                "common.loading": "Chargement...",
                "common.error": "Erreur",
                "common.success": "Succès",
                "common.warning": "Avertissement",
                "common.info": "Information",
                
                # Authentication
                "auth.login": "Connexion",
                "auth.signup": "S'inscrire",
                "auth.email": "E-mail",
                "auth.password": "Mot de passe",
                "auth.forgot_password": "Mot de passe oublié?",
                "auth.reset_password": "Réinitialiser le mot de passe",
                "auth.two_factor": "Authentification à deux facteurs",
                
                # Campaigns
                "campaign.title": "Campagnes",
                "campaign.create": "Créer une Campagne",
                "campaign.name": "Nom de la Campagne",
                "campaign.status": "Statut",
                "campaign.budget": "Budget",
                "campaign.performance": "Performance",
                "campaign.impressions": "Impressions",
                "campaign.clicks": "Clics",
                "campaign.conversions": "Conversions",
                "campaign.ctr": "Taux de Clics",
                "campaign.cpc": "Coût Par Clic",
                "campaign.roas": "Retour sur Investissement Publicitaire",
                
                # Analytics
                "analytics.overview": "Vue d'ensemble des Analyses",
                "analytics.metrics": "Métriques Clés",
                "analytics.reports": "Rapports",
                "analytics.insights": "Insights IA",
                "analytics.export_data": "Exporter les Données",
                
                # AI Features
                "ai.content_generation": "Génération de Contenu par IA",
                "ai.optimization": "Optimisation par IA",
                "ai.predictions": "Prédictions IA",
                "ai.recommendations": "Recommandations IA",
                
                # Errors
                "error.not_found": "Non trouvé",
                "error.unauthorized": "Non autorisé",
                "error.server_error": "Erreur serveur",
                "error.validation": "Erreur de validation",
                "error.network": "Erreur réseau"
            }
        }
        
        # Add more languages with basic translations
        for lang in self.supported_languages:
            if lang not in self.translations:
                # Copy English as fallback
                self.translations[lang] = self.translations[Language.EN].copy()
    
    def _load_locale_data(self):
        """Load locale-specific data (date formats, currencies, etc.)"""
        self.locale_data = {
            Language.EN: {
                "date_format": "MM/DD/YYYY",
                "time_format": "h:mm A",
                "currency": "USD",
                "currency_symbol": "$",
                "decimal_separator": ".",
                "thousands_separator": ",",
                "direction": "ltr"
            },
            Language.ES: {
                "date_format": "DD/MM/YYYY",
                "time_format": "HH:mm",
                "currency": "EUR",
                "currency_symbol": "€",
                "decimal_separator": ",",
                "thousands_separator": ".",
                "direction": "ltr"
            },
            Language.FR: {
                "date_format": "DD/MM/YYYY",
                "time_format": "HH:mm",
                "currency": "EUR",
                "currency_symbol": "€",
                "decimal_separator": ",",
                "thousands_separator": " ",
                "direction": "ltr"
            },
            Language.DE: {
                "date_format": "DD.MM.YYYY",
                "time_format": "HH:mm",
                "currency": "EUR",
                "currency_symbol": "€",
                "decimal_separator": ",",
                "thousands_separator": ".",
                "direction": "ltr"
            },
            Language.JA: {
                "date_format": "YYYY/MM/DD",
                "time_format": "HH:mm",
                "currency": "JPY",
                "currency_symbol": "¥",
                "decimal_separator": ".",
                "thousands_separator": ",",
                "direction": "ltr"
            },
            Language.ZH: {
                "date_format": "YYYY/MM/DD",
                "time_format": "HH:mm",
                "currency": "CNY",
                "currency_symbol": "¥",
                "decimal_separator": ".",
                "thousands_separator": ",",
                "direction": "ltr"
            },
            Language.AR: {
                "date_format": "DD/MM/YYYY",
                "time_format": "HH:mm",
                "currency": "USD",
                "currency_symbol": "$",
                "decimal_separator": ".",
                "thousands_separator": ",",
                "direction": "rtl"
            },
            Language.HE: {
                "date_format": "DD/MM/YYYY",
                "time_format": "HH:mm",
                "currency": "ILS",
                "currency_symbol": "₪",
                "decimal_separator": ".",
                "thousands_separator": ",",
                "direction": "rtl"
            }
        }
        
        # Set default locale data for missing languages
        for lang in self.supported_languages:
            if lang not in self.locale_data:
                self.locale_data[lang] = self.locale_data[Language.EN].copy()
    
    def translate(
        self,
        key: str,
        language: Union[str, Language],
        params: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Translate a key to the specified language
        
        Args:
            key: Translation key (e.g., "common.welcome")
            language: Target language
            params: Parameters for string formatting
        
        Returns:
            Translated string
        """
        
        # Convert string to Language enum if needed
        if isinstance(language, str):
            try:
                language = Language(language.lower())
            except ValueError:
                language = self.default_language
        
        # Get translations for language
        lang_translations = self.translations.get(language, {})
        
        # Get translation or fallback to English
        translation = lang_translations.get(key)
        if not translation:
            translation = self.translations[self.default_language].get(key, key)
        
        # Apply parameters if provided
        if params:
            try:
                translation = translation.format(**params)
            except Exception as e:
                logger.error(f"Translation formatting error: {str(e)}")
        
        return translation
    
    def translate_bulk(
        self,
        keys: List[str],
        language: Union[str, Language]
    ) -> Dict[str, str]:
        """Translate multiple keys at once"""
        
        translations = {}
        for key in keys:
            translations[key] = self.translate(key, language)
        
        return translations
    
    def get_locale_data(
        self,
        language: Union[str, Language]
    ) -> Dict[str, Any]:
        """Get locale-specific formatting data"""
        
        if isinstance(language, str):
            try:
                language = Language(language.lower())
            except ValueError:
                language = self.default_language
        
        return self.locale_data.get(language, self.locale_data[self.default_language])
    
    def format_number(
        self,
        number: float,
        language: Union[str, Language],
        decimal_places: int = 2
    ) -> str:
        """Format number according to locale"""
        
        locale_data = self.get_locale_data(language)
        
        # Format with decimal places
        formatted = f"{number:,.{decimal_places}f}"
        
        # Replace separators according to locale
        if locale_data["thousands_separator"] != ",":
            formatted = formatted.replace(",", "TEMP")
            formatted = formatted.replace(".", locale_data["decimal_separator"])
            formatted = formatted.replace("TEMP", locale_data["thousands_separator"])
        elif locale_data["decimal_separator"] != ".":
            formatted = formatted.replace(".", locale_data["decimal_separator"])
        
        return formatted
    
    def format_currency(
        self,
        amount: float,
        language: Union[str, Language],
        currency_override: Optional[str] = None
    ) -> str:
        """Format currency according to locale"""
        
        locale_data = self.get_locale_data(language)
        currency_symbol = locale_data["currency_symbol"]
        
        if currency_override:
            # Use override currency if provided
            currency_symbol = self._get_currency_symbol(currency_override)
        
        formatted_number = self.format_number(amount, language)
        
        # Position currency symbol based on locale
        if language in [Language.EN, Language.JA, Language.ZH]:
            return f"{currency_symbol}{formatted_number}"
        else:
            return f"{formatted_number} {currency_symbol}"
    
    def format_date(
        self,
        date: datetime,
        language: Union[str, Language],
        include_time: bool = False
    ) -> str:
        """Format date according to locale"""
        
        locale_data = self.get_locale_data(language)
        date_format = locale_data["date_format"]
        
        # Convert format to Python strftime format
        format_map = {
            "YYYY": "%Y",
            "YY": "%y",
            "MM": "%m",
            "DD": "%d",
            "HH": "%H",
            "mm": "%M",
            "h": "%I",
            "A": "%p"
        }
        
        for key, value in format_map.items():
            date_format = date_format.replace(key, value)
        
        if include_time:
            time_format = locale_data["time_format"]
            for key, value in format_map.items():
                time_format = time_format.replace(key, value)
            date_format = f"{date_format} {time_format}"
        
        return date.strftime(date_format)
    
    def get_supported_languages(self) -> List[Dict[str, str]]:
        """Get list of supported languages with metadata"""
        
        languages = []
        
        language_names = {
            Language.EN: "English",
            Language.ES: "Español",
            Language.FR: "Français",
            Language.DE: "Deutsch",
            Language.IT: "Italiano",
            Language.PT: "Português",
            Language.NL: "Nederlands",
            Language.JA: "日本語",
            Language.ZH: "简体中文",
            Language.ZH_TW: "繁體中文",
            Language.KO: "한국어",
            Language.AR: "العربية",
            Language.HE: "עברית",
            Language.RU: "Русский",
            Language.PL: "Polski",
            Language.TR: "Türkçe",
            Language.SV: "Svenska",
            Language.NO: "Norsk",
            Language.DA: "Dansk",
            Language.FI: "Suomi"
        }
        
        for lang in self.supported_languages:
            locale_data = self.locale_data.get(lang, {})
            languages.append({
                "code": lang.value,
                "name": language_names.get(lang, lang.value),
                "native_name": language_names.get(lang, lang.value),
                "direction": locale_data.get("direction", "ltr"),
                "is_default": lang == self.default_language
            })
        
        return languages
    
    def detect_language(
        self,
        accept_language_header: Optional[str] = None,
        user_preference: Optional[str] = None
    ) -> Language:
        """Detect user's preferred language"""
        
        # Priority: user preference > browser preference > default
        
        if user_preference:
            try:
                return Language(user_preference.lower())
            except ValueError:
                pass
        
        if accept_language_header:
            # Parse Accept-Language header
            available_locales = [lang.value for lang in self.supported_languages]
            
            try:
                # Use babel to negotiate locale
                best_match = negotiate_locale(
                    [accept_language_header],
                    available_locales
                )
                
                if best_match:
                    return Language(best_match)
            except Exception as e:
                logger.error(f"Language detection error: {str(e)}")
        
        return self.default_language
    
    def _get_currency_symbol(self, currency_code: str) -> str:
        """Get currency symbol for a currency code"""
        
        currency_symbols = {
            "USD": "$",
            "EUR": "€",
            "GBP": "£",
            "JPY": "¥",
            "CNY": "¥",
            "KRW": "₩",
            "INR": "₹",
            "AUD": "A$",
            "CAD": "C$",
            "CHF": "Fr",
            "SEK": "kr",
            "NOK": "kr",
            "DKK": "kr",
            "PLN": "zł",
            "TRY": "₺",
            "RUB": "₽",
            "BRL": "R$",
            "MXN": "$",
            "ILS": "₪"
        }
        
        return currency_symbols.get(currency_code, currency_code)
    
    async def add_translation(
        self,
        key: str,
        translations: Dict[str, str]
    ) -> bool:
        """Add or update a translation dynamically"""
        
        try:
            for lang, translation in translations.items():
                if lang in self.translations:
                    self.translations[lang][key] = translation
            
            # Cache the update
            await cache_service.set(
                f"translation:{key}",
                translations,
                ttl=86400  # 24 hours
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to add translation: {str(e)}")
            return False
    
    async def get_translation_coverage(
        self,
        language: Union[str, Language]
    ) -> Dict[str, Any]:
        """Get translation coverage statistics for a language"""
        
        if isinstance(language, str):
            try:
                language = Language(language.lower())
            except ValueError:
                return {"error": "Invalid language"}
        
        total_keys = len(self.translations[self.default_language])
        translated_keys = len(self.translations.get(language, {}))
        
        missing_keys = []
        for key in self.translations[self.default_language]:
            if key not in self.translations.get(language, {}):
                missing_keys.append(key)
        
        coverage_percentage = (translated_keys / total_keys * 100) if total_keys > 0 else 0
        
        return {
            "language": language.value,
            "total_keys": total_keys,
            "translated_keys": translated_keys,
            "missing_keys": len(missing_keys),
            "coverage_percentage": round(coverage_percentage, 2),
            "missing_keys_sample": missing_keys[:10]  # First 10 missing keys
        }
    
    def export_translations(
        self,
        language: Union[str, Language],
        format: str = "json"
    ) -> Union[str, bytes]:
        """Export translations for a language"""
        
        if isinstance(language, str):
            try:
                language = Language(language.lower())
            except ValueError:
                raise ValueError("Invalid language")
        
        translations = self.translations.get(language, {})
        
        if format == "json":
            return json.dumps(translations, indent=2, ensure_ascii=False)
        
        elif format == "po":
            # Create PO file
            po = polib.POFile()
            po.metadata = {
                'Project-Id-Version': 'HODOS Marketing Platform',
                'Language': language.value,
                'Content-Type': 'text/plain; charset=utf-8',
                'Content-Transfer-Encoding': '8bit',
            }
            
            # Add translations
            for key, value in translations.items():
                entry = polib.POEntry(
                    msgid=key,
                    msgstr=value
                )
                po.append(entry)
            
            return str(po)
        
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def import_translations(
        self,
        language: Union[str, Language],
        content: Union[str, bytes],
        format: str = "json"
    ) -> Dict[str, Any]:
        """Import translations for a language"""
        
        if isinstance(language, str):
            try:
                language = Language(language.lower())
            except ValueError:
                raise ValueError("Invalid language")
        
        imported_count = 0
        errors = []
        
        try:
            if format == "json":
                translations = json.loads(content)
                
                for key, value in translations.items():
                    if isinstance(value, str):
                        self.translations[language][key] = value
                        imported_count += 1
                    else:
                        errors.append(f"Invalid value for key: {key}")
            
            elif format == "po":
                po = polib.pofile(content if isinstance(content, str) else content.decode())
                
                for entry in po:
                    if entry.msgstr:
                        self.translations[language][entry.msgid] = entry.msgstr
                        imported_count += 1
            
            else:
                raise ValueError(f"Unsupported format: {format}")
        
        except Exception as e:
            errors.append(str(e))
        
        return {
            "imported_count": imported_count,
            "errors": errors,
            "success": len(errors) == 0
        }


# Global instance
localization_service = LocalizationService()