"""Google Ads API integration service."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.cache import cached
from core.config_secure import settings
from models.campaign import Campaign, CampaignStatus
from models.platform_integration import AdAccount, PlatformIntegration, SyncLog
from services.platform_connectors.base import (
    Ad,
    AdSet,
    Campaign as CampaignModel,
    CampaignMetrics,
    TargetingSpec,
)


class GoogleAdsService:
    """Google Ads API integration."""

    def __init__(self):
        self.client: GoogleAdsClient | None = None

    def _get_client(self, refresh_token: str) -> GoogleAdsClient:
        """Create Google Ads client with credentials."""
        if not self.client:
            # Create configuration
            config = {
                "developer_token": settings.GOOGLE_ADS_DEVELOPER_TOKEN,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "use_proto_plus": True,
            }

            self.client = GoogleAdsClient.load_from_dict(config)

        return self.client

    async def get_customer_accounts(
        self,
        integration: PlatformIntegration,
    ) -> list[AdAccount]:
        """Get all accessible Google Ads accounts."""
        client = self._get_client(integration.refresh_token)
        customer_service = client.get_service("CustomerService")

        # Get accessible customers
        customer_resource_names = await asyncio.to_thread(
            customer_service.list_accessible_customers,
        )

        accounts = []
        googleads_service = client.get_service("GoogleAdsService")

        for resource_name in customer_resource_names.resource_names:
            customer_id = resource_name.split("/")[-1]

            # Get customer details
            query = f"""
                SELECT
                    customer.id,
                    customer.descriptive_name,
                    customer.currency_code,
                    customer.time_zone
                FROM customer
                WHERE customer.resource_name = '{resource_name}'
            """

            response = await asyncio.to_thread(
                googleads_service.search,
                customer_id=customer_id,
                query=query,
            )

            for row in response:
                customer = row.customer

                ad_account = AdAccount(
                    integration_id=integration.id,
                    platform="google",
                    platform_account_id=str(customer.id),
                    name=customer.descriptive_name,
                    currency=customer.currency_code,
                    timezone=customer.time_zone,
                    account_data={
                        "resource_name": resource_name,
                    },
                )
                accounts.append(ad_account)

        return accounts

    async def create_campaign(
        self,
        integration: PlatformIntegration,
        customer_id: str,
        campaign: CampaignModel,
    ) -> dict[str, Any]:
        """Create Google Ads campaign."""
        client = self._get_client(integration.refresh_token)
        campaign_service = client.get_service("CampaignService")

        # Create campaign operation
        campaign_operation = client.get_type("CampaignOperation")
        campaign_obj = campaign_operation.create

        # Set campaign properties
        campaign_obj.name = campaign.name
        campaign_obj.status = self._map_campaign_status(campaign.status)

        # Set advertising channel and type
        if campaign.objective == "conversions":
            campaign_obj.advertising_channel_type = (
                client.enums.AdvertisingChannelTypeEnum.SEARCH
            )
        elif campaign.objective == "traffic":
            campaign_obj.advertising_channel_type = (
                client.enums.AdvertisingChannelTypeEnum.DISPLAY
            )
        elif campaign.objective == "awareness":
            campaign_obj.advertising_channel_type = (
                client.enums.AdvertisingChannelTypeEnum.VIDEO
            )
        else:
            campaign_obj.advertising_channel_type = (
                client.enums.AdvertisingChannelTypeEnum.SEARCH
            )

        # Set budget
        budget_resource_name = await self._create_budget(
            client,
            customer_id,
            campaign.name,
            campaign.budget_daily or campaign.budget_lifetime,
            is_daily=bool(campaign.budget_daily),
        )
        campaign_obj.campaign_budget = budget_resource_name

        # Set bidding strategy
        if campaign.objective == "conversions":
            campaign_obj.target_cpa.target_cpa_micros = 10000000  # $10 target CPA
        else:
            campaign_obj.manual_cpc.enhanced_cpc_enabled = True

        # Create campaign
        try:
            response = await asyncio.to_thread(
                campaign_service.mutate_campaigns,
                customer_id=customer_id,
                operations=[campaign_operation],
            )

            result = response.results[0]

            return {
                "id": result.resource_name.split("/")[-1],
                "resource_name": result.resource_name,
            }

        except GoogleAdsException as ex:
            self._handle_google_ads_exception(ex)

    async def create_ad_group(
        self,
        integration: PlatformIntegration,
        customer_id: str,
        adset: AdSet,
    ) -> dict[str, Any]:
        """Create Google Ads ad group (equivalent to AdSet)."""
        client = self._get_client(integration.refresh_token)
        ad_group_service = client.get_service("AdGroupService")

        # Create ad group operation
        ad_group_operation = client.get_type("AdGroupOperation")
        ad_group = ad_group_operation.create

        # Set properties
        ad_group.name = adset.name
        ad_group.campaign = f"customers/{customer_id}/campaigns/{adset.campaign_id}"
        ad_group.status = self._map_campaign_status(adset.status)

        # Set bidding
        if adset.bid_amount:
            ad_group.cpc_bid_micros = int(adset.bid_amount * 1000000)

        # Create ad group
        try:
            response = await asyncio.to_thread(
                ad_group_service.mutate_ad_groups,
                customer_id=customer_id,
                operations=[ad_group_operation],
            )

            result = response.results[0]

            # Apply targeting through criteria
            await self._apply_targeting(
                client,
                customer_id,
                result.resource_name,
                adset.targeting,
            )

            return {
                "id": result.resource_name.split("/")[-1],
                "resource_name": result.resource_name,
            }

        except GoogleAdsException as ex:
            self._handle_google_ads_exception(ex)

    async def create_ad(
        self,
        integration: PlatformIntegration,
        customer_id: str,
        ad: Ad,
    ) -> dict[str, Any]:
        """Create Google Ads ad."""
        client = self._get_client(integration.refresh_token)
        ad_service = client.get_service("AdService")

        # Create ad operation
        ad_operation = client.get_type("AdOperation")
        ad_obj = ad_operation.create

        # Set properties
        ad_obj.name = ad.name
        ad_obj.ad_group = f"customers/{customer_id}/ad_groups/{ad.adset_id}"

        # Create ad based on type
        if ad.creative.ad_type == "search":
            # Responsive search ad
            ad_obj.responsive_search_ad.headlines.extend(
                [
                    self._create_ad_text_asset(client, ad.creative.title),
                    self._create_ad_text_asset(
                        client,
                        ad.creative.headline or ad.creative.title,
                    ),
                    self._create_ad_text_asset(
                        client, ad.creative.call_to_action or "Learn More"
                    ),
                ],
            )

            ad_obj.responsive_search_ad.descriptions.extend(
                [
                    self._create_ad_text_asset(client, ad.creative.body[:90]),
                    self._create_ad_text_asset(
                        client,
                        ad.creative.description or ad.creative.body[:90],
                    ),
                ]
            )

            ad_obj.responsive_search_ad.path1 = "path1"
            ad_obj.responsive_search_ad.path2 = "path2"

        elif ad.creative.ad_type == "display":
            # Responsive display ad
            ad_obj.responsive_display_ad.headlines.extend(
                [
                    self._create_ad_text_asset(client, ad.creative.title),
                ],
            )

            ad_obj.responsive_display_ad.long_headline = self._create_ad_text_asset(
                client,
                ad.creative.headline or ad.creative.title,
            )

            ad_obj.responsive_display_ad.descriptions.extend(
                [
                    self._create_ad_text_asset(client, ad.creative.body[:90]),
                ],
            )

            ad_obj.responsive_display_ad.business_name = self._create_ad_text_asset(
                client,
                "Your Business",
            )

            # Add images if available
            if ad.creative.image_url:
                # Note: Image needs to be uploaded first
                pass

        # Set final URLs
        ad_obj.final_urls.append(ad.creative.link_url)

        # Create ad
        try:
            response = await asyncio.to_thread(
                ad_service.mutate_ads,
                customer_id=customer_id,
                operations=[ad_operation],
            )

            result = response.results[0]

            return {
                "id": result.resource_name.split("/")[-1],
                "resource_name": result.resource_name,
            }

        except GoogleAdsException as ex:
            self._handle_google_ads_exception(ex)

    async def get_campaign_metrics(
        self,
        integration: PlatformIntegration,
        customer_id: str,
        campaign_id: str,
        date_start: datetime,
        date_end: datetime,
    ) -> CampaignMetrics:
        """Get campaign performance metrics."""
        client = self._get_client(integration.refresh_token)
        googleads_service = client.get_service("GoogleAdsService")

        # Build query
        query = f"""
            SELECT
                campaign.id,
                campaign.name,
                metrics.impressions,
                metrics.clicks,
                metrics.conversions,
                metrics.cost_micros,
                metrics.average_cpc,
                metrics.average_cpm,
                metrics.ctr,
                metrics.conversion_rate
            FROM campaign
            WHERE campaign.id = {campaign_id}
                AND segments.date BETWEEN '{date_start.strftime("%Y-%m-%d")}'
                AND '{date_end.strftime("%Y-%m-%d")}'
        """

        response = await asyncio.to_thread(
            googleads_service.search,
            customer_id=customer_id,
            query=query,
        )

        # Aggregate metrics
        total_impressions = 0
        total_clicks = 0
        total_conversions = 0
        total_cost = 0

        for row in response:
            metrics = row.metrics
            total_impressions += metrics.impressions
            total_clicks += metrics.clicks
            total_conversions += metrics.conversions
            total_cost += metrics.cost_micros

        # Convert cost from micros to currency
        spend = Decimal(str(total_cost / 1000000))

        # Calculate derived metrics
        cpc = (
            Decimal(str(total_cost / total_clicks / 1000000))
            if total_clicks > 0
            else None
        )
        cpm = (
            Decimal(str(total_cost / total_impressions * 1000 / 1000000))
            if total_impressions > 0
            else None
        )
        ctr = (
            (total_clicks / total_impressions * 100) if total_impressions > 0 else None
        )
        conversion_rate = (
            (total_conversions / total_clicks * 100) if total_clicks > 0 else None
        )

        return CampaignMetrics(
            campaign_id=campaign_id,
            impressions=total_impressions,
            clicks=total_clicks,
            conversions=int(total_conversions),
            spend=spend,
            cpc=cpc,
            cpm=cpm,
            ctr=ctr,
            conversion_rate=conversion_rate,
            date_start=date_start.date(),
            date_end=date_end.date(),
        )

    async def sync_campaigns(
        self,
        db: AsyncSession,
        integration: PlatformIntegration,
    ) -> SyncLog:
        """Sync all campaigns from Google Ads."""
        sync_log = SyncLog(
            integration_id=integration.id,
            sync_type="campaigns",
            status="started",
        )
        db.add(sync_log)
        await db.commit()

        try:
            # Get all ad accounts
            ad_accounts = await db.execute(
                select(AdAccount).where(
                    AdAccount.integration_id == integration.id,
                    AdAccount.is_active,
                ),
            )

            records_synced = 0
            records_failed = 0

            client = self._get_client(integration.refresh_token)
            googleads_service = client.get_service("GoogleAdsService")

            for ad_account in ad_accounts.scalars():
                try:
                    # Get campaigns
                    query = """
                        SELECT
                            campaign.id,
                            campaign.name,
                            campaign.status,
                            campaign.campaign_budget,
                            campaign.advertising_channel_type
                        FROM campaign
                        WHERE campaign.status != 'REMOVED'
                    """

                    response = await asyncio.to_thread(
                        googleads_service.search,
                        customer_id=ad_account.platform_account_id,
                        query=query,
                    )

                    for row in response:
                        campaign_data = {
                            "id": str(row.campaign.id),
                            "name": row.campaign.name,
                            "status": row.campaign.status.name,
                            "channel_type": row.campaign.advertising_channel_type.name,
                            "budget_resource": row.campaign.campaign_budget,
                        }

                        # Get budget details
                        budget_data = await self._get_budget_details(
                            client,
                            ad_account.platform_account_id,
                            row.campaign.campaign_budget,
                        )
                        campaign_data.update(budget_data)

                        # Update or create campaign
                        await self._sync_campaign(db, ad_account, campaign_data)
                        records_synced += 1

                except Exception as e:
                    records_failed += 1
                    sync_log.error_message = str(e)

            # Update sync log
            sync_log.status = "completed"
            sync_log.completed_at = datetime.now(UTC)
            sync_log.records_synced = records_synced
            sync_log.records_failed = records_failed

            # Update integration sync time
            integration.last_sync_at = datetime.now(UTC)

        except Exception as e:
            sync_log.status = "failed"
            sync_log.error_message = str(e)
            sync_log.completed_at = datetime.now(UTC)

        await db.commit()
        return sync_log

    async def _create_budget(
        self,
        client: GoogleAdsClient,
        customer_id: str,
        name: str,
        amount: float,
        is_daily: bool = True,
    ) -> str:
        """Create campaign budget and return resource name."""
        budget_service = client.get_service("CampaignBudgetService")

        # Create budget operation
        budget_operation = client.get_type("CampaignBudgetOperation")
        budget = budget_operation.create

        budget.name = f"{name} Budget"
        budget.amount_micros = int(amount * 1000000)

        if is_daily:
            budget.delivery_method = client.enums.BudgetDeliveryMethodEnum.STANDARD
        else:
            budget.explicitly_shared = False

        # Create budget
        response = await asyncio.to_thread(
            budget_service.mutate_campaign_budgets,
            customer_id=customer_id,
            operations=[budget_operation],
        )

        return response.results[0].resource_name

    async def _apply_targeting(
        self,
        client: GoogleAdsClient,
        customer_id: str,
        ad_group_resource: str,
        targeting: TargetingSpec,
    ):
        """Apply targeting criteria to ad group."""
        criterion_service = client.get_service("AdGroupCriterionService")
        operations = []

        # Age targeting
        if targeting.age_min or targeting.age_max:
            # Google Ads uses predefined age ranges
            age_ranges = self._get_age_ranges(targeting.age_min, targeting.age_max)
            for age_range in age_ranges:
                operation = client.get_type("AdGroupCriterionOperation")
                criterion = operation.create
                criterion.ad_group = ad_group_resource
                criterion.age_range.type_ = age_range
                operations.append(operation)

        # Gender targeting
        if targeting.genders:
            for gender in targeting.genders:
                operation = client.get_type("AdGroupCriterionOperation")
                criterion = operation.create
                criterion.ad_group = ad_group_resource
                criterion.gender.type_ = self._map_gender(gender)
                operations.append(operation)

        # Location targeting
        for location in targeting.locations:
            if location.get("type") == "country":
                # Get location ID for country
                location_id = await self._get_location_id(client, location["code"])
                if location_id:
                    operation = client.get_type("AdGroupCriterionOperation")
                    criterion = operation.create
                    criterion.ad_group = ad_group_resource
                    criterion.location.geo_target_constant = (
                        f"geoTargetConstants/{location_id}"
                    )
                    operations.append(operation)

        # Keyword targeting (for search campaigns)
        for interest in targeting.interests[:10]:  # Limit keywords
            operation = client.get_type("AdGroupCriterionOperation")
            criterion = operation.create
            criterion.ad_group = ad_group_resource
            criterion.keyword.text = interest["name"]
            criterion.keyword.match_type = client.enums.KeywordMatchTypeEnum.BROAD
            operations.append(operation)

        # Apply all criteria
        if operations:
            await asyncio.to_thread(
                criterion_service.mutate_ad_group_criteria,
                customer_id=customer_id,
                operations=operations,
            )

    def _create_ad_text_asset(self, client: GoogleAdsClient, text: str):
        """Create ad text asset."""
        ad_text_asset = client.get_type("AdTextAsset")
        ad_text_asset.text = text
        return ad_text_asset

    def _map_campaign_status(self, status: CampaignStatus) -> Any:
        """Map our status to Google Ads status."""
        status_map = {
            CampaignStatus.DRAFT: "PAUSED",
            CampaignStatus.ACTIVE: "ENABLED",
            CampaignStatus.PAUSED: "PAUSED",
            CampaignStatus.COMPLETED: "PAUSED",
            CampaignStatus.ARCHIVED: "REMOVED",
        }

        # Get the enum from client when needed
        return status_map.get(status, "PAUSED")

    def _map_gender(self, gender: str) -> Any:
        """Map gender string to Google Ads gender type."""
        gender_map = {
            "male": "MALE",
            "female": "FEMALE",
            "other": "UNDETERMINED",
        }

        return gender_map.get(gender.lower(), "UNDETERMINED")

    def _get_age_ranges(self, age_min: int | None, age_max: int | None) -> list[str]:
        """Convert age range to Google Ads age ranges."""
        ranges = []

        # Google Ads age ranges
        google_ranges = [
            ("AGE_RANGE_18_24", 18, 24),
            ("AGE_RANGE_25_34", 25, 34),
            ("AGE_RANGE_35_44", 35, 44),
            ("AGE_RANGE_45_54", 45, 54),
            ("AGE_RANGE_55_64", 55, 64),
            ("AGE_RANGE_65_UP", 65, 999),
        ]

        for range_name, range_min, range_max in google_ranges:
            # Include range if it overlaps with targeting
            if age_max is None or range_min <= age_max:
                if age_min is None or range_max >= age_min:
                    ranges.append(range_name)

        return ranges

    async def _get_location_id(
        self,
        client: GoogleAdsClient,
        country_code: str,
    ) -> str | None:
        """Get Google Ads location ID for country code."""
        # Common country mappings
        country_map = {
            "US": "2840",  # United States
            "GB": "2826",  # United Kingdom
            "CA": "2124",  # Canada
            "AU": "2036",  # Australia
            "DE": "2276",  # Germany
            "FR": "2250",  # France
            "ES": "2724",  # Spain
            "IT": "2380",  # Italy
            "JP": "2392",  # Japan
            "BR": "2076",  # Brazil
        }

        return country_map.get(country_code.upper())

    async def _get_budget_details(
        self,
        client: GoogleAdsClient,
        customer_id: str,
        budget_resource: str,
    ) -> dict[str, Any]:
        """Get budget details for a campaign."""
        googleads_service = client.get_service("GoogleAdsService")

        query = f"""
            SELECT
                campaign_budget.amount_micros,
                campaign_budget.explicitly_shared
            FROM campaign_budget
            WHERE campaign_budget.resource_name = '{budget_resource}'
        """

        response = await asyncio.to_thread(
            googleads_service.search,
            customer_id=customer_id,
            query=query,
        )

        for row in response:
            budget = row.campaign_budget
            return {
                "daily_budget": budget.amount_micros / 1000000,
                "is_shared": budget.explicitly_shared,
            }

        return {}

    async def _sync_campaign(
        self,
        db: AsyncSession,
        ad_account: AdAccount,
        campaign_data: dict[str, Any],
    ):
        """Sync individual campaign."""
        # Find existing campaign
        result = await db.execute(
            select(Campaign).where(
                Campaign.platform_campaign_id == campaign_data["id"],
            ),
        )
        campaign = result.scalar_one_or_none()

        if not campaign:
            # Create new campaign
            campaign = Campaign(
                workspace_id=ad_account.integration.workspace_id,
                platform="google",
                platform_campaign_id=campaign_data["id"],
                ad_account_id=ad_account.id,
            )
            db.add(campaign)

        # Update campaign data
        campaign.name = campaign_data["name"]
        campaign.status = self._map_google_status(campaign_data["status"])

        if campaign_data.get("daily_budget"):
            campaign.daily_budget = campaign_data["daily_budget"]

        # Map channel type to objective
        channel_map = {
            "SEARCH": "conversions",
            "DISPLAY": "traffic",
            "VIDEO": "awareness",
            "SHOPPING": "conversions",
        }
        campaign.config = {
            "channel_type": campaign_data["channel_type"],
            "objective": channel_map.get(campaign_data["channel_type"], "traffic"),
        }

        await db.commit()

    def _map_google_status(self, google_status: str) -> CampaignStatus:
        """Map Google Ads status to our status."""
        status_map = {
            "ENABLED": CampaignStatus.ACTIVE,
            "PAUSED": CampaignStatus.PAUSED,
            "REMOVED": CampaignStatus.ARCHIVED,
        }

        return status_map.get(google_status, CampaignStatus.DRAFT)

    def _handle_google_ads_exception(self, ex: GoogleAdsException):
        """Handle Google Ads API exceptions."""
        errors = []

        for error in ex.failure.errors:
            errors.append(
                {
                    "error_code": error.error_code,
                    "message": error.message,
                },
            )

        raise Exception(f"Google Ads API error: {json.dumps(errors)}")

    @cached(ttl=300, key_prefix="google_ads_insights")
    async def get_account_insights(
        self,
        integration: PlatformIntegration,
        customer_id: str,
        date_range: int = 7,
    ) -> dict[str, Any]:
        """Get account-level insights with caching."""
        client = self._get_client(integration.refresh_token)
        googleads_service = client.get_service("GoogleAdsService")

        # Validate date_range to prevent injection
        if not isinstance(date_range, int) or date_range < 1 or date_range > 365:
            raise ValueError("Invalid date_range: must be integer between 1 and 365")
        
        end_date = datetime.now(UTC)
        start_date = end_date - timedelta(days=date_range)
        
        # Format dates safely - datetime objects can't contain injection payloads
        start_date_str = start_date.strftime("%Y-%m-%d")
        end_date_str = end_date.strftime("%Y-%m-%d")
        
        # Additional validation - ensure date format is correct
        import re
        date_pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(date_pattern, start_date_str) or not re.match(date_pattern, end_date_str):
            raise ValueError("Invalid date format generated")

        query = f"""
            SELECT
                metrics.impressions,
                metrics.clicks,
                metrics.conversions,
                metrics.cost_micros,
                metrics.average_cpc,
                metrics.average_cpm,
                metrics.ctr
            FROM customer
            WHERE segments.date BETWEEN '{start_date_str}'
                AND '{end_date_str}'
        """

        response = await asyncio.to_thread(
            googleads_service.search,
            customer_id=customer_id,
            query=query,
        )

        # Aggregate metrics
        total_impressions = 0
        total_clicks = 0
        total_conversions = 0
        total_cost = 0

        for row in response:
            metrics = row.metrics
            total_impressions += metrics.impressions
            total_clicks += metrics.clicks
            total_conversions += metrics.conversions
            total_cost += metrics.cost_micros

        return {
            "impressions": total_impressions,
            "clicks": total_clicks,
            "conversions": total_conversions,
            "spend": total_cost / 1000000,
            "cpc": (total_cost / total_clicks / 1000000) if total_clicks > 0 else 0,
            "cpm": (total_cost / total_impressions * 1000 / 1000000)
            if total_impressions > 0
            else 0,
            "ctr": (total_clicks / total_impressions * 100)
            if total_impressions > 0
            else 0,
        }


# Global instance
google_ads_service = GoogleAdsService()
