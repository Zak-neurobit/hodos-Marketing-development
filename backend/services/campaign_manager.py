"""
Unified Campaign Management Service
Manages campaigns across all platforms
"""

from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date
from enum import Enum
import asyncio
from loguru import logger

from services.platform_connectors import (
    PlatformConnector,
    FacebookConnector,
    GoogleConnector,
    TikTokConnector,
    LinkedInConnector,
    Campaign,
    AdSet,
    Ad,
    CampaignStatus,
    CampaignObjective,
    CampaignMetrics
)
from models import User, Campaign as DBCampaign, PlatformType


class PlatformManager:
    """Manages platform connectors and operations"""
    
    def __init__(self):
        self.connectors: Dict[PlatformType, PlatformConnector] = {}
    
    def add_connector(self, platform: PlatformType, config: Dict[str, Any]):
        """Initialize and add a platform connector"""
        connector_map = {
            PlatformType.FACEBOOK: FacebookConnector,
            PlatformType.GOOGLE: GoogleConnector,
            PlatformType.TIKTOK: TikTokConnector,
            PlatformType.LINKEDIN: LinkedInConnector
        }
        
        connector_class = connector_map.get(platform)
        if connector_class:
            self.connectors[platform] = connector_class(config)
        else:
            raise ValueError(f"Unsupported platform: {platform}")
    
    def get_connector(self, platform: PlatformType) -> Optional[PlatformConnector]:
        """Get connector for a platform"""
        return self.connectors.get(platform)
    
    async def get_all_accounts(self) -> Dict[PlatformType, List[Any]]:
        """Get accounts from all connected platforms"""
        results = {}
        
        tasks = []
        platforms = []
        
        for platform, connector in self.connectors.items():
            tasks.append(connector.get_accounts())
            platforms.append(platform)
        
        if tasks:
            accounts_lists = await asyncio.gather(*tasks, return_exceptions=True)
            
            for platform, accounts in zip(platforms, accounts_lists):
                if isinstance(accounts, Exception):
                    logger.error(f"Error fetching {platform} accounts: {accounts}")
                    results[platform] = []
                else:
                    results[platform] = accounts
        
        return results


class CampaignManager:
    """Unified campaign management across platforms"""
    
    def __init__(self, platform_manager: PlatformManager):
        self.platform_manager = platform_manager
    
    async def create_campaign(
        self,
        platform: PlatformType,
        account_id: str,
        campaign: Campaign
    ) -> Campaign:
        """Create campaign on a specific platform"""
        connector = self.platform_manager.get_connector(platform)
        if not connector:
            raise ValueError(f"No connector available for {platform}")
        
        return await connector.create_campaign(account_id, campaign)
    
    async def create_multi_platform_campaign(
        self,
        campaign_data: Dict[str, Any],
        platforms: List[PlatformType],
        account_mapping: Dict[PlatformType, str]
    ) -> Dict[PlatformType, Union[Campaign, Exception]]:
        """Create the same campaign across multiple platforms"""
        results = {}
        
        # Base campaign
        base_campaign = Campaign(
            name=campaign_data["name"],
            objective=CampaignObjective(campaign_data["objective"]),
            budget_daily=campaign_data.get("budget_daily"),
            budget_lifetime=campaign_data.get("budget_lifetime"),
            start_time=campaign_data.get("start_time"),
            end_time=campaign_data.get("end_time")
        )
        
        # Create on each platform
        tasks = []
        platform_list = []
        
        for platform in platforms:
            if platform in account_mapping:
                connector = self.platform_manager.get_connector(platform)
                if connector:
                    # Clone campaign for platform
                    platform_campaign = base_campaign.model_copy()
                    platform_campaign.name = f"{base_campaign.name} - {platform.value}"
                    
                    tasks.append(
                        connector.create_campaign(
                            account_mapping[platform],
                            platform_campaign
                        )
                    )
                    platform_list.append(platform)
        
        if tasks:
            campaign_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for platform, result in zip(platform_list, campaign_results):
                results[platform] = result
        
        return results
    
    async def update_campaign(
        self,
        platform: PlatformType,
        campaign_id: str,
        updates: Dict[str, Any]
    ) -> Campaign:
        """Update campaign on a platform"""
        connector = self.platform_manager.get_connector(platform)
        if not connector:
            raise ValueError(f"No connector available for {platform}")
        
        return await connector.update_campaign(campaign_id, updates)
    
    async def pause_campaigns(
        self,
        campaigns: List[Dict[str, Any]]
    ) -> Dict[str, bool]:
        """Pause multiple campaigns across platforms"""
        results = {}
        tasks = []
        campaign_keys = []
        
        for campaign in campaigns:
            platform = PlatformType(campaign["platform"])
            connector = self.platform_manager.get_connector(platform)
            
            if connector:
                tasks.append(connector.pause_campaign(campaign["campaign_id"]))
                campaign_keys.append(f"{platform.value}:{campaign['campaign_id']}")
        
        if tasks:
            pause_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for key, result in zip(campaign_keys, pause_results):
                results[key] = result if isinstance(result, bool) else False
        
        return results
    
    async def get_campaign_metrics(
        self,
        platform: PlatformType,
        campaign_id: str,
        date_start: date,
        date_end: date
    ) -> CampaignMetrics:
        """Get campaign metrics from a platform"""
        connector = self.platform_manager.get_connector(platform)
        if not connector:
            raise ValueError(f"No connector available for {platform}")
        
        return await connector.get_campaign_metrics(
            campaign_id,
            date_start,
            date_end
        )
    
    async def get_multi_platform_metrics(
        self,
        campaigns: List[Dict[str, Any]],
        date_start: date,
        date_end: date
    ) -> Dict[str, CampaignMetrics]:
        """Get metrics for multiple campaigns across platforms"""
        results = {}
        tasks = []
        campaign_keys = []
        
        for campaign in campaigns:
            platform = PlatformType(campaign["platform"])
            connector = self.platform_manager.get_connector(platform)
            
            if connector:
                tasks.append(
                    connector.get_campaign_metrics(
                        campaign["campaign_id"],
                        date_start,
                        date_end
                    )
                )
                campaign_keys.append(f"{platform.value}:{campaign['campaign_id']}")
        
        if tasks:
            metrics_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for key, result in zip(campaign_keys, metrics_results):
                if not isinstance(result, Exception):
                    results[key] = result
                else:
                    logger.error(f"Error fetching metrics for {key}: {result}")
        
        return results
    
    async def duplicate_campaign_to_platforms(
        self,
        source_platform: PlatformType,
        source_campaign_id: str,
        target_platforms: List[PlatformType],
        account_mapping: Dict[PlatformType, str],
        name_suffix: str = "Copy"
    ) -> Dict[PlatformType, Union[Campaign, Exception]]:
        """Duplicate a campaign from one platform to others"""
        results = {}
        
        # Get source campaign
        source_connector = self.platform_manager.get_connector(source_platform)
        if not source_connector:
            raise ValueError(f"No connector available for {source_platform}")
        
        try:
            source_campaign = await source_connector.get_campaign(source_campaign_id)
        except Exception as e:
            logger.error(f"Error fetching source campaign: {e}")
            raise
        
        # Create on target platforms
        tasks = []
        platform_list = []
        
        for platform in target_platforms:
            if platform in account_mapping:
                connector = self.platform_manager.get_connector(platform)
                if connector:
                    # Clone campaign
                    new_campaign = source_campaign.model_copy()
                    new_campaign.id = None
                    new_campaign.name = f"{source_campaign.name} - {name_suffix} {platform.value}"
                    new_campaign.status = CampaignStatus.DRAFT
                    
                    tasks.append(
                        connector.create_campaign(
                            account_mapping[platform],
                            new_campaign
                        )
                    )
                    platform_list.append(platform)
        
        if tasks:
            campaign_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for platform, result in zip(platform_list, campaign_results):
                results[platform] = result
        
        return results
    
    async def optimize_campaign_budgets(
        self,
        campaigns: List[Dict[str, Any]],
        total_budget: float,
        optimization_metric: str = "roas"
    ) -> Dict[str, float]:
        """Optimize budget allocation across campaigns based on performance"""
        # Get metrics for all campaigns
        date_end = date.today()
        date_start = date_end.replace(day=1)  # Start of month
        
        metrics = await self.get_multi_platform_metrics(
            campaigns,
            date_start,
            date_end
        )
        
        # Calculate performance scores
        scores = {}
        total_score = 0
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            
            if campaign_metrics:
                if optimization_metric == "roas":
                    score = float(campaign_metrics.roas or 0)
                elif optimization_metric == "cpa":
                    # Lower CPA is better, so invert
                    cpa = float(campaign_metrics.spend / campaign_metrics.conversions) if campaign_metrics.conversions > 0 else float('inf')
                    score = 1 / cpa if cpa > 0 else 0
                elif optimization_metric == "ctr":
                    score = float(campaign_metrics.ctr or 0)
                else:
                    score = 1  # Equal distribution
                
                scores[key] = max(score, 0.1)  # Minimum score to avoid zero allocation
                total_score += scores[key]
        
        # Allocate budget proportionally
        budget_allocation = {}
        
        if total_score > 0:
            for key, score in scores.items():
                budget_allocation[key] = (score / total_score) * total_budget
        else:
            # Equal distribution if no metrics
            per_campaign = total_budget / len(campaigns)
            for campaign in campaigns:
                key = f"{campaign['platform']}:{campaign['campaign_id']}"
                budget_allocation[key] = per_campaign
        
        return budget_allocation