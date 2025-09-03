"""Affiliate marketing module - modular structure for affiliate program management."""

from .agent import AffiliateMarketingAgent
from .base import AffiliateBaseAgent, AffiliateType, CommissionStructure, ProgramTier
from .commission_calculator import calculate_commissions
from .optimization import optimize_affiliate_performance
from .program_setup import setup_affiliate_program
from .recruitment import recruit_affiliates
from .tracking import track_affiliate_sales

__all__ = [
    "AffiliateBaseAgent",
    "AffiliateMarketingAgent", 
    "AffiliateType",
    "CommissionStructure",
    "ProgramTier",
    "calculate_commissions",
    "optimize_affiliate_performance",
    "recruit_affiliates",
    "setup_affiliate_program",
    "track_affiliate_sales",
]
