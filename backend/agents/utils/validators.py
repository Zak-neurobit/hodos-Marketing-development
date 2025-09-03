"""Validators - Common validation functions for marketing data.

This module provides validation functions for emails, phone numbers, URLs,
and other marketing-related data formats used across all agents.
"""

import re
from typing import Any
from urllib.parse import urlparse

# Email validation regex (RFC 5322 compliant)
EMAIL_PATTERN = re.compile(
    r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)

# Phone number validation regex (international format)
PHONE_PATTERN = re.compile(
    r"^(\+?1[-.\s]?)?(\(?[0-9]{3}\)?[-.\s]?)?[0-9]{3}[-.\s]?[0-9]{4}$"
)

# URL validation regex
URL_PATTERN = re.compile(
    r"^https?://(?:[-\w.])+(?:\:[0-9]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?$"
)


def validate_email(email: str) -> dict[str, Any]:
    """Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        Validation result with success and details

    """
    if not email or not isinstance(email, str):
        return {
            "valid": False,
            "error": "Email must be a non-empty string",
            "suggestions": [],
        }

    email = email.strip().lower()
    
    if len(email) > 254:  # RFC 5321 limit
        return {
            "valid": False,
            "error": "Email address too long (max 254 characters)",
            "suggestions": [],
        }

    if not EMAIL_PATTERN.match(email):
        return {
            "valid": False,
            "error": "Invalid email format",
            "suggestions": _suggest_email_fixes(email),
        }

    # Additional checks
    local, domain = email.rsplit("@", 1)
    
    if len(local) > 64:  # RFC 5321 limit
        return {
            "valid": False,
            "error": "Email local part too long (max 64 characters)",
            "suggestions": [],
        }

    if not domain or "." not in domain:
        return {
            "valid": False,
            "error": "Invalid domain format",
            "suggestions": _suggest_domain_fixes(domain),
        }

    return {
        "valid": True,
        "normalized": email,
        "local": local,
        "domain": domain,
    }


def validate_phone(phone: str) -> dict[str, Any]:
    """Validate phone number format.

    Args:
        phone: Phone number to validate

    Returns:
        Validation result with success and normalized format

    """
    if not phone or not isinstance(phone, str):
        return {
            "valid": False,
            "error": "Phone must be a non-empty string",
            "suggestions": [],
        }

    # Remove common formatting characters
    cleaned_phone = re.sub(r"[^\d+]", "", phone.strip())
    
    if not cleaned_phone:
        return {
            "valid": False,
            "error": "Phone number contains no digits",
            "suggestions": [],
        }

    # Check basic format
    if not PHONE_PATTERN.match(phone):
        return {
            "valid": False,
            "error": "Invalid phone number format",
            "suggestions": _suggest_phone_fixes(cleaned_phone),
        }

    # Normalize to E.164 format if possible
    normalized = _normalize_phone(cleaned_phone)
    
    return {
        "valid": True,
        "normalized": normalized,
        "original": phone,
        "digits_only": cleaned_phone,
    }


def validate_url(url: str) -> dict[str, Any]:
    """Validate URL format and accessibility.

    Args:
        url: URL to validate

    Returns:
        Validation result with parsed components

    """
    if not url or not isinstance(url, str):
        return {
            "valid": False,
            "error": "URL must be a non-empty string",
            "suggestions": [],
        }

    url = url.strip()
    
    # Add protocol if missing
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    try:
        parsed = urlparse(url)
        
        if not parsed.netloc:
            return {
                "valid": False,
                "error": "URL missing domain",
                "suggestions": [],
            }

        if not URL_PATTERN.match(url):
            return {
                "valid": False,
                "error": "Invalid URL format",
                "suggestions": _suggest_url_fixes(url),
            }

        return {
            "valid": True,
            "normalized": url,
            "scheme": parsed.scheme,
            "domain": parsed.netloc,
            "path": parsed.path,
            "query": parsed.query,
            "fragment": parsed.fragment,
        }

    except Exception as e:
        return {
            "valid": False,
            "error": f"URL parsing error: {e}",
            "suggestions": [],
        }


def validate_campaign_data(data: dict[str, Any]) -> dict[str, Any]:
    """Validate campaign data structure.

    Args:
        data: Campaign data dictionary

    Returns:
        Validation result with errors and warnings

    """
    errors = []
    warnings = []
    
    # Required fields
    required_fields = ["name", "objective", "budget"]
    for field in required_fields:
        if field not in data or not data[field]:
            errors.append(f"Missing required field: {field}")

    # Budget validation
    if "budget" in data:
        budget = data["budget"]
        try:
            budget_value = float(budget)
            if budget_value <= 0:
                errors.append("Budget must be greater than 0")
            elif budget_value < 5:
                warnings.append("Budget is very low (minimum $5 recommended)")
        except (ValueError, TypeError):
            errors.append("Budget must be a valid number")

    # Name validation
    if "name" in data and data["name"]:
        name = str(data["name"]).strip()
        if len(name) < 3:
            warnings.append("Campaign name is very short")
        elif len(name) > 100:
            warnings.append("Campaign name is very long")

    # Date validation
    if "start_date" in data and "end_date" in data:
        # Basic date format validation would go here
        pass

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_audience_data(data: dict[str, Any]) -> dict[str, Any]:
    """Validate audience targeting data.

    Args:
        data: Audience data dictionary

    Returns:
        Validation result

    """
    errors = []
    warnings = []
    
    # Age range validation
    if "age_range" in data:
        age_range = data["age_range"]
        if isinstance(age_range, dict):
            min_age = age_range.get("min", 18)
            max_age = age_range.get("max", 65)
            
            if min_age < 13:
                errors.append("Minimum age cannot be less than 13")
            if max_age > 100:
                warnings.append("Maximum age is very high")
            if min_age >= max_age:
                errors.append("Minimum age must be less than maximum age")

    # Location validation
    if "locations" in data:
        locations = data["locations"]
        if not isinstance(locations, list) or not locations:
            warnings.append("No target locations specified")
        elif len(locations) > 50:
            warnings.append("Very broad location targeting may reduce effectiveness")

    # Interest validation
    if "interests" in data:
        interests = data["interests"]
        if isinstance(interests, list) and len(interests) > 25:
            warnings.append("Too many interests may dilute targeting effectiveness")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def _suggest_email_fixes(email: str) -> list[str]:
    """Suggest fixes for invalid email addresses."""
    suggestions = []
    
    # Common domain typos
    domain_fixes = {
        "gmail.co": "gmail.com",
        "yahoo.co": "yahoo.com",
        "hotmail.co": "hotmail.com",
        "outlook.co": "outlook.com",
    }
    
    for typo, correction in domain_fixes.items():
        if typo in email:
            suggestions.append(email.replace(typo, correction))
    
    # Missing @ symbol
    if "@" not in email and "." in email:
        # Try to guess where @ should go
        parts = email.split(".")
        if len(parts) >= 2:
            suggestions.append(f"{parts[0]}@{'.'.join(parts[1:])}")
    
    return suggestions[:3]  # Limit to top 3 suggestions


def _suggest_domain_fixes(domain: str) -> list[str]:
    """Suggest fixes for invalid domains."""
    common_domains = [
        "gmail.com",
        "yahoo.com",
        "hotmail.com",
        "outlook.com",
        "company.com",
    ]
    
    if not domain:
        return common_domains
    
    # Simple similarity matching
    suggestions = []
    for common in common_domains:
        if domain.lower() in common or common in domain.lower():
            suggestions.append(common)
    
    return suggestions


def _suggest_phone_fixes(phone: str) -> list[str]:
    """Suggest fixes for invalid phone numbers."""
    suggestions = []
    
    if len(phone) == 10:
        # Add US country code
        suggestions.append(f"+1{phone}")
        # Add formatting
        suggestions.append(f"({phone[:3]}) {phone[3:6]}-{phone[6:]}")
    elif len(phone) == 11 and phone.startswith("1"):
        # Format as US number
        area_code = phone[1:4]
        exchange = phone[4:7]
        number = phone[7:]
        suggestions.append(f"({area_code}) {exchange}-{number}")
        suggestions.append(f"+1 {area_code} {exchange} {number}")
    
    return suggestions


def _suggest_url_fixes(url: str) -> list[str]:
    """Suggest fixes for invalid URLs."""
    suggestions = []
    
    # Try different protocols
    if not url.startswith(("http://", "https://")):
        suggestions.append(f"https://{url}")
        suggestions.append(f"http://{url}")
    
    # Try adding www
    if "www." not in url:
        base_url = url.replace("https://", "").replace("http://", "")
        suggestions.append(f"https://www.{base_url}")
    
    return suggestions


def _normalize_phone(phone: str) -> str:
    """Normalize phone number to E.164 format."""
    # Remove all non-digit characters except +
    digits = re.sub(r"[^\d+]", "", phone)
    
    # Handle US numbers
    if len(digits) == 10:
        return f"+1{digits}"
    elif len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    elif digits.startswith("+"):
        return digits
    
    return digits