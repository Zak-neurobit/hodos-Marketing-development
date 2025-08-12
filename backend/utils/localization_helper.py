"""
Localization Helper
Utilities for frontend integration and translation management
"""

from typing import Dict, Any, List, Optional
import json
from pathlib import Path

from services.localization_service import Language, localization_service


class LocalizationHelper:
    """Helper class for localization utilities"""
    
    @staticmethod
    def generate_frontend_types() -> str:
        """Generate TypeScript types for frontend"""
        
        # Get all translation keys
        all_keys = list(localization_service.translations[Language.EN].keys())
        
        # Generate TypeScript interface
        typescript_code = """// Auto-generated localization types
// Do not edit manually

export enum Language {
"""
        
        # Add language enum
        for lang in Language:
            lang_name = localization_service.get_supported_languages()
            name = next((l["name"] for l in lang_name if l["code"] == lang.value), lang.value)
            typescript_code += f'  {lang.name} = "{lang.value}", // {name}\n'
        
        typescript_code += """}

export interface LocaleData {
  date_format: string;
  time_format: string;
  currency: string;
  currency_symbol: string;
  decimal_separator: string;
  thousands_separator: string;
  direction: 'ltr' | 'rtl';
}

export interface TranslationKeys {
"""
        
        # Group keys by prefix
        key_groups = {}
        for key in all_keys:
            prefix = key.split('.')[0]
            if prefix not in key_groups:
                key_groups[prefix] = []
            key_groups[prefix].append(key)
        
        # Generate nested interface
        for prefix, keys in sorted(key_groups.items()):
            typescript_code += f"  {prefix}: {{\n"
            for key in sorted(keys):
                key_name = key.split('.', 1)[1] if '.' in key else key
                typescript_code += f'    {key_name}: string;\n'
            typescript_code += "  };\n"
        
        typescript_code += """}

export interface LanguageInfo {
  code: string;
  name: string;
  native_name: string;
  direction: 'ltr' | 'rtl';
  is_default: boolean;
}

export interface TranslationBundle {
  language: Language;
  translations: TranslationKeys;
  locale: LocaleData;
}
"""
        
        return typescript_code
    
    @staticmethod
    def generate_react_hooks() -> str:
        """Generate React hooks for localization"""
        
        return """// Auto-generated React localization hooks
// Do not edit manually

import { useState, useEffect, useContext, createContext } from 'react';
import { Language, TranslationKeys, LocaleData, TranslationBundle } from './localization.types';

interface LocalizationContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: string, params?: Record<string, any>) => string;
  formatNumber: (number: number, decimals?: number) => string;
  formatCurrency: (amount: number, currency?: string) => string;
  formatDate: (date: Date | string, includeTime?: boolean) => string;
  locale: LocaleData;
  isLoading: boolean;
}

const LocalizationContext = createContext<LocalizationContextType | null>(null);

export const useLocalization = () => {
  const context = useContext(LocalizationContext);
  if (!context) {
    throw new Error('useLocalization must be used within LocalizationProvider');
  }
  return context;
};

export const LocalizationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguage] = useState<Language>(Language.EN);
  const [translations, setTranslations] = useState<TranslationKeys | null>(null);
  const [locale, setLocale] = useState<LocaleData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadTranslations(language);
  }, [language]);

  const loadTranslations = async (lang: Language) => {
    setIsLoading(true);
    try {
      const response = await fetch(`/api/v1/localization/ui-bundle/${lang}`);
      const data = await response.json();
      
      if (data.status === 'success') {
        setTranslations(data.data.translations);
        setLocale(data.data.locale);
      }
    } catch (error) {
      console.error('Failed to load translations:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const t = (key: string, params?: Record<string, any>): string => {
    if (!translations) return key;
    
    const keys = key.split('.');
    let value: any = translations;
    
    for (const k of keys) {
      value = value?.[k];
      if (!value) return key;
    }
    
    if (typeof value !== 'string') return key;
    
    // Replace parameters
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        value = value.replace(`{${k}}`, String(v));
      });
    }
    
    return value;
  };

  const formatNumber = (number: number, decimals: number = 2): string => {
    if (!locale) return number.toString();
    
    const formatted = number.toFixed(decimals);
    const [whole, decimal] = formatted.split('.');
    
    const wholePart = whole.replace(/\\B(?=(\\d{3})+(?!\\d))/g, locale.thousands_separator);
    
    return decimal ? `${wholePart}${locale.decimal_separator}${decimal}` : wholePart;
  };

  const formatCurrency = (amount: number, currency?: string): string => {
    const symbol = currency || locale?.currency_symbol || '$';
    const formatted = formatNumber(amount);
    
    // Position based on language
    if ([Language.EN, Language.JA, Language.ZH].includes(language)) {
      return `${symbol}${formatted}`;
    }
    return `${formatted} ${symbol}`;
  };

  const formatDate = (date: Date | string, includeTime: boolean = false): string => {
    if (!locale) return date.toString();
    
    const d = typeof date === 'string' ? new Date(date) : date;
    
    // Simple formatting - in production use a proper date library
    const pad = (n: number) => n.toString().padStart(2, '0');
    
    let formatted = locale.date_format
      .replace('YYYY', d.getFullYear().toString())
      .replace('MM', pad(d.getMonth() + 1))
      .replace('DD', pad(d.getDate()));
    
    if (includeTime) {
      const hours = d.getHours();
      const minutes = pad(d.getMinutes());
      const ampm = hours >= 12 ? 'PM' : 'AM';
      const hour12 = hours % 12 || 12;
      
      let timeFormatted = locale.time_format
        .replace('HH', pad(hours))
        .replace('h', hour12.toString())
        .replace('mm', minutes)
        .replace('A', ampm);
      
      formatted += ' ' + timeFormatted;
    }
    
    return formatted;
  };

  return (
    <LocalizationContext.Provider
      value={{
        language,
        setLanguage,
        t,
        formatNumber,
        formatCurrency,
        formatDate,
        locale: locale || {
          date_format: 'MM/DD/YYYY',
          time_format: 'h:mm A',
          currency: 'USD',
          currency_symbol: '$',
          decimal_separator: '.',
          thousands_separator: ',',
          direction: 'ltr'
        },
        isLoading
      }}
    >
      {children}
    </LocalizationContext.Provider>
  );
};

// Additional utility hooks

export const useTranslation = (namespace?: string) => {
  const { t } = useLocalization();
  
  return {
    t: namespace ? (key: string, params?: Record<string, any>) => t(`${namespace}.${key}`, params) : t
  };
};

export const useLanguageDetection = () => {
  const { setLanguage } = useLocalization();
  
  useEffect(() => {
    // Detect language on mount
    const detectLanguage = async () => {
      try {
        const response = await fetch('/api/v1/localization/detect', {
          headers: {
            'Accept-Language': navigator.language
          }
        });
        const data = await response.json();
        
        if (data.status === 'success' && data.data.detected_language) {
          setLanguage(data.data.detected_language as Language);
        }
      } catch (error) {
        console.error('Language detection failed:', error);
      }
    };
    
    detectLanguage();
  }, [setLanguage]);
};
"""
    
    @staticmethod
    def generate_vue_plugin() -> str:
        """Generate Vue.js plugin for localization"""
        
        return """// Auto-generated Vue localization plugin
// Do not edit manually

import { App, ref, computed, reactive } from 'vue';
import { Language, TranslationKeys, LocaleData } from './localization.types';

interface LocalizationState {
  language: Language;
  translations: TranslationKeys | null;
  locale: LocaleData | null;
  isLoading: boolean;
}

const state = reactive<LocalizationState>({
  language: Language.EN,
  translations: null,
  locale: null,
  isLoading: false
});

const loadTranslations = async (language: Language) => {
  state.isLoading = true;
  try {
    const response = await fetch(`/api/v1/localization/ui-bundle/${language}`);
    const data = await response.json();
    
    if (data.status === 'success') {
      state.translations = data.data.translations;
      state.locale = data.data.locale;
    }
  } catch (error) {
    console.error('Failed to load translations:', error);
  } finally {
    state.isLoading = false;
  }
};

const t = (key: string, params?: Record<string, any>): string => {
  if (!state.translations) return key;
  
  const keys = key.split('.');
  let value: any = state.translations;
  
  for (const k of keys) {
    value = value?.[k];
    if (!value) return key;
  }
  
  if (typeof value !== 'string') return key;
  
  // Replace parameters
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      value = value.replace(`{${k}}`, String(v));
    });
  }
  
  return value;
};

const formatNumber = (number: number, decimals: number = 2): string => {
  if (!state.locale) return number.toString();
  
  const formatted = number.toFixed(decimals);
  const [whole, decimal] = formatted.split('.');
  
  const wholePart = whole.replace(/\\B(?=(\\d{3})+(?!\\d))/g, state.locale.thousands_separator);
  
  return decimal ? `${wholePart}${state.locale.decimal_separator}${decimal}` : wholePart;
};

const formatCurrency = (amount: number, currency?: string): string => {
  const symbol = currency || state.locale?.currency_symbol || '$';
  const formatted = formatNumber(amount);
  
  // Position based on language
  if ([Language.EN, Language.JA, Language.ZH].includes(state.language)) {
    return `${symbol}${formatted}`;
  }
  return `${formatted} ${symbol}`;
};

const formatDate = (date: Date | string, includeTime: boolean = false): string => {
  if (!state.locale) return date.toString();
  
  const d = typeof date === 'string' ? new Date(date) : date;
  
  // Simple formatting - in production use a proper date library
  const pad = (n: number) => n.toString().padStart(2, '0');
  
  let formatted = state.locale.date_format
    .replace('YYYY', d.getFullYear().toString())
    .replace('MM', pad(d.getMonth() + 1))
    .replace('DD', pad(d.getDate()));
  
  if (includeTime) {
    const hours = d.getHours();
    const minutes = pad(d.getMinutes());
    const ampm = hours >= 12 ? 'PM' : 'AM';
    const hour12 = hours % 12 || 12;
    
    let timeFormatted = state.locale.time_format
      .replace('HH', pad(hours))
      .replace('h', hour12.toString())
      .replace('mm', minutes)
      .replace('A', ampm);
    
    formatted += ' ' + timeFormatted;
  }
  
  return formatted;
};

export const localizationPlugin = {
  install(app: App) {
    // Load initial translations
    loadTranslations(state.language);
    
    // Provide global properties
    app.config.globalProperties.$t = t;
    app.config.globalProperties.$language = computed(() => state.language);
    app.config.globalProperties.$locale = computed(() => state.locale);
    app.config.globalProperties.$setLanguage = async (lang: Language) => {
      state.language = lang;
      await loadTranslations(lang);
    };
    
    // Provide composable
    app.provide('localization', {
      language: computed(() => state.language),
      setLanguage: async (lang: Language) => {
        state.language = lang;
        await loadTranslations(lang);
      },
      t,
      formatNumber,
      formatCurrency,
      formatDate,
      locale: computed(() => state.locale),
      isLoading: computed(() => state.isLoading)
    });
  }
};

// Composable
export const useLocalization = () => {
  const localization = inject('localization');
  if (!localization) {
    throw new Error('Localization plugin not installed');
  }
  return localization;
};
"""
    
    @staticmethod
    def export_for_translators(language: Language, format: str = "xlsx") -> bytes:
        """Export translations in a format suitable for translators"""
        
        import pandas as pd
        from io import BytesIO
        
        # Get English (base) and target language translations
        base_translations = localization_service.translations[Language.EN]
        target_translations = localization_service.translations.get(language, {})
        
        # Create dataframe
        data = []
        for key, english_text in base_translations.items():
            data.append({
                "Key": key,
                "English": english_text,
                language.value.upper(): target_translations.get(key, ""),
                "Context": key.split('.')[0],  # First part of key as context
                "Character Limit": "",  # Translator can fill if needed
                "Notes": ""  # Translator notes
            })
        
        df = pd.DataFrame(data)
        
        # Export to Excel
        if format == "xlsx":
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Translations')
                
                # Add formatting
                worksheet = writer.sheets['Translations']
                worksheet.column_dimensions['A'].width = 30  # Key column
                worksheet.column_dimensions['B'].width = 50  # English column
                worksheet.column_dimensions['C'].width = 50  # Target language column
            
            return output.getvalue()
        
        # Export to CSV
        elif format == "csv":
            return df.to_csv(index=False).encode('utf-8')
        
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    @staticmethod
    def validate_translation_completeness() -> Dict[str, Any]:
        """Validate translation completeness across all languages"""
        
        base_keys = set(localization_service.translations[Language.EN].keys())
        report = {
            "total_keys": len(base_keys),
            "languages": {}
        }
        
        for lang in Language:
            if lang == Language.EN:
                continue
            
            lang_keys = set(localization_service.translations.get(lang, {}).keys())
            missing_keys = base_keys - lang_keys
            extra_keys = lang_keys - base_keys
            
            report["languages"][lang.value] = {
                "translated_keys": len(lang_keys),
                "missing_keys": len(missing_keys),
                "extra_keys": len(extra_keys),
                "coverage_percentage": (len(lang_keys) / len(base_keys) * 100) if base_keys else 0,
                "status": "complete" if not missing_keys else "incomplete"
            }
        
        return report


# Export singleton instance
localization_helper = LocalizationHelper()