"""GHL Conversions Module.

Handles form submissions, call conversions, revenue attribution, and customer lifetime value tracking.
Provides comprehensive conversion tracking with advanced attribution models.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

from langchain_core.tools import tool
from loguru import logger

from core.monitoring import capture_exception, increment_counter

from .base import BaseGHLAgent


class GHLConversionsAgent(BaseGHLAgent):
    """Conversion tracking agent for GHL integration."""

    @tool
    async def track_form_submissions(
        self, workspace_id: str, tracking_options: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        """
        Tracks all form submissions across the platform and converts them
        into structured conversion data with lead scoring and attribution.

        Args:
            workspace_id: Workspace identifier
            tracking_options: Configuration for form tracking

        Returns:
            Dict containing form submission tracking results

        """
        try:
            tracking_options = tracking_options or {}

            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}

            # Get recent form submissions
            lookback_hours = tracking_options.get("lookback_hours", 24)
            form_submissions = await self._fetch_recent_form_submissions(
                workspace_id,
                lookback_hours,
            )

            tracking_results = {
                "submissions_processed": 0,
                "conversions_created": 0,
                "lead_score_calculated": 0,
                "attribution_completed": 0,
                "errors": [],
            }

            # Process each form submission
            for submission in form_submissions:
                try:
                    # Check if already processed
                    if await self._submission_already_processed(submission["id"]):
                        continue

                    # Extract and normalize form data
                    normalized_data = await self._normalize_form_data(submission)

                    # Find or create visitor record
                    visitor = await self._find_or_create_visitor(
                        workspace_id,
                        normalized_data,
                    )

                    # Calculate lead score
                    lead_score = await self._calculate_lead_score_from_form(
                        normalized_data,
                        submission["form_id"],
                        visitor,
                    )
                    tracking_results["lead_score_calculated"] += 1

                    # Determine conversion type and value
                    conversion_info = await self._determine_conversion_info(
                        submission["form_id"],
                        normalized_data,
                    )

                    # Create conversion record
                    conversion_data = {
                        "workspace_id": workspace_id,
                        "visitor_id": visitor["id"],
                        "conversion_type": conversion_info["type"],
                        "conversion_name": submission.get(
                            "form_name",
                            "Form Submission",
                        ),
                        "form_id": submission["form_id"],
                        "lead_quality_score": lead_score,
                        "revenue": conversion_info.get("value", 0.0),
                        "converted_at": submission["submitted_at"],
                    }

                    # Perform attribution analysis
                    attribution_results = await self._perform_form_attribution(
                        visitor["id"],
                        submission["submitted_at"],
                    )

                    conversion_data.update(
                        {
                            "attribution_model_used": attribution_results["model"],
                            "attribution_results": attribution_results["results"],
                            "direct_channel": attribution_results.get("direct_channel"),
                            "direct_source": attribution_results.get("direct_source"),
                        },
                    )

                    tracking_results["attribution_completed"] += 1

                    # Save conversion to database
                    from models.conversion_tracking import Conversion

                    async with self.session.begin():
                        new_conversion = Conversion(**conversion_data)
                        self.session.add(new_conversion)
                        await self.session.flush()
                        conversion_id = new_conversion.id

                    tracking_results["conversions_created"] += 1

                    # Update GHL contact with lead score and tags
                    await self._update_ghl_contact_from_form(
                        submission["contact_id"],
                        lead_score,
                        normalized_data,
                    )

                    # Trigger automated workflows based on form submission
                    if tracking_options.get("trigger_workflows", True):
                        await self._trigger_form_submission_workflows(
                            workspace_id,
                            submission,
                            conversion_id,
                            lead_score,
                        )

                    # Mark as processed
                    await self._mark_submission_processed(submission["id"])

                    tracking_results["submissions_processed"] += 1

                    logger.info(
                        f"Processed form submission {submission['id']} as conversion",
                    )

                except Exception as submission_error:
                    error_msg = f"Error processing submission {submission.get('id')}: {submission_error!s}"
                    tracking_results["errors"].append(error_msg)
                    logger.error(error_msg)

            # Setup form tracking automation if not exists
            if tracking_options.get("setup_automation", True):
                await self._setup_form_tracking_automation(
                    workspace_id,
                    tracking_options,
                )

            # Update metrics
            self.automation_metrics["conversions_tracked"] += tracking_results[
                "conversions_created"
            ]

            return {
                "success": True,
                "tracking_results": tracking_results,
                "automation_active": True,
                "next_check_at": datetime.now(UTC) + timedelta(minutes=10),
            }

        except Exception as e:
            logger.error(f"Error tracking form submissions: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    @tool
    async def monitor_call_conversions(
        self, workspace_id: str, monitoring_options: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        """
        Tracks phone calls as conversions with call recording analysis,
        outcome classification, and attribution to marketing campaigns.

        Args:
            workspace_id: Workspace identifier
            monitoring_options: Configuration for call monitoring

        Returns:
            Dict containing call conversion monitoring results

        """
        try:
            monitoring_options = monitoring_options or {}

            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}

            # Get recent calls
            lookback_hours = monitoring_options.get("lookback_hours", 24)
            calls = await self._fetch_recent_calls(workspace_id, lookback_hours)

            monitoring_results = {
                "calls_processed": 0,
                "conversions_identified": 0,
                "qualified_leads": 0,
                "appointments_scheduled": 0,
                "sales_made": 0,
                "attribution_completed": 0,
                "errors": [],
            }

            # Process each call
            for call in calls:
                try:
                    # Check if already processed
                    if await self._call_already_processed(call["id"]):
                        continue

                    # Analyze call data
                    call_analysis = await self._analyze_call_conversion(call)

                    if call_analysis["is_conversion"]:
                        # Find or create visitor record
                        visitor = await self._find_or_create_visitor_from_call(
                            workspace_id,
                            call,
                        )

                        # Determine conversion type based on call outcome
                        conversion_type = call_analysis["conversion_type"]
                        conversion_value = call_analysis.get("conversion_value", 0.0)

                        # Create conversion record
                        conversion_data = {
                            "workspace_id": workspace_id,
                            "visitor_id": visitor["id"],
                            "conversion_type": conversion_type,
                            "conversion_name": f"Phone Call - {conversion_type.title()}",
                            "revenue": conversion_value,
                            "lead_quality_score": call_analysis.get(
                                "quality_score",
                                0.0,
                            ),
                            "converted_at": call["call_time"],
                        }

                        # Perform attribution analysis
                        attribution_results = await self._perform_call_attribution(
                            visitor["id"],
                            call["call_time"],
                            call.get("tracking_number"),
                        )

                        conversion_data.update(
                            {
                                "attribution_model_used": attribution_results["model"],
                                "attribution_results": attribution_results["results"],
                                "direct_channel": "phone",
                                "direct_source": call.get("source", "direct"),
                            },
                        )

                        monitoring_results["attribution_completed"] += 1

                        # Save conversion to database
                        from models.conversion_tracking import Conversion

                        async with self.session.begin():
                            new_conversion = Conversion(**conversion_data)
                            self.session.add(new_conversion)
                            await self.session.flush()
                            conversion_id = new_conversion.id

                        monitoring_results["conversions_identified"] += 1

                        # Update counters based on conversion type
                        if conversion_type == "lead":
                            monitoring_results["qualified_leads"] += 1
                        elif conversion_type == "appointment":
                            monitoring_results["appointments_scheduled"] += 1
                        elif conversion_type in ["purchase", "sale"]:
                            monitoring_results["sales_made"] += 1

                        # Update GHL contact with call information
                        if call.get("contact_id"):
                            await self._update_ghl_contact_from_call(
                                call["contact_id"],
                                call_analysis,
                            )

                        # Trigger automated workflows based on call outcome
                        if monitoring_options.get("trigger_workflows", True):
                            await self._trigger_call_conversion_workflows(
                                workspace_id,
                                call,
                                conversion_id,
                                call_analysis,
                            )

                        logger.info(
                            f"Processed call {call['id']} as {conversion_type} conversion",
                        )

                    # Mark call as processed
                    await self._mark_call_processed(call["id"])

                    monitoring_results["calls_processed"] += 1

                except Exception as call_error:
                    error_msg = (
                        f"Error processing call {call.get('id')}: {call_error!s}"
                    )
                    monitoring_results["errors"].append(error_msg)
                    logger.error(error_msg)

            # Setup call monitoring automation if not exists
            if monitoring_options.get("setup_automation", True):
                await self._setup_call_monitoring_automation(
                    workspace_id,
                    monitoring_options,
                )

            # Update metrics
            self.automation_metrics["call_conversions_tracked"] = monitoring_results[
                "conversions_identified"
            ]

            return {
                "success": True,
                "monitoring_results": monitoring_results,
                "automation_active": True,
                "next_check_at": datetime.now(UTC) + timedelta(minutes=5),
            }

        except Exception as e:
            logger.error(f"Error monitoring call conversions: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    @tool
    async def track_revenue_attribution(
        self, workspace_id: str, attribution_options: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        """
        Attributes revenue to marketing campaigns, channels, and touchpoints
        using advanced multi-touch attribution models.

        Args:
            workspace_id: Workspace identifier
            attribution_options: Configuration for attribution analysis

        Returns:
            Dict containing revenue attribution results

        """
        try:
            attribution_options = attribution_options or {}

            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}

            # Get recent revenue events
            lookback_days = attribution_options.get("lookback_days", 30)
            revenue_events = await self._fetch_revenue_events(
                workspace_id,
                lookback_days,
            )

            attribution_results = {
                "revenue_events_processed": 0,
                "total_revenue_attributed": 0.0,
                "channel_attribution": {},
                "campaign_attribution": {},
                "touchpoint_attribution": {},
                "attribution_model": attribution_options.get("model", "data_driven"),
                "errors": [],
            }

            # Initialize attribution model
            attribution_model = await self._initialize_attribution_model(
                workspace_id,
                attribution_options.get("model", "data_driven"),
            )

            # Process each revenue event
            for revenue_event in revenue_events:
                try:
                    # Check if already attributed
                    if await self._revenue_already_attributed(revenue_event["id"]):
                        continue

                    # Get customer journey for this revenue event
                    visitor_id = revenue_event.get("visitor_id")
                    if not visitor_id:
                        # Try to find visitor by contact ID or email
                        visitor_id = await self._find_visitor_by_revenue_event(
                            revenue_event,
                        )

                    if not visitor_id:
                        logger.warning(
                            f"No visitor found for revenue event {revenue_event['id']}",
                        )
                        continue

                    # Fetch customer journey touchpoints
                    lookback_window = attribution_options.get(
                        "lookback_window_days",
                        30,
                    )
                    touchpoints = await self._fetch_customer_touchpoints(
                        visitor_id, revenue_event["occurred_at"], lookback_window
                    )

                    if not touchpoints:
                        logger.info(
                            f"No touchpoints found for revenue event {revenue_event['id']}",
                        )
                        continue

                    # Apply attribution model
                    attribution_weights = await self._calculate_attribution_weights(
                        touchpoints,
                        revenue_event,
                        attribution_model,
                    )

                    revenue_amount = float(revenue_event["amount"])

                    # Distribute revenue across touchpoints
                    for touchpoint_id, weight in attribution_weights.items():
                        attributed_revenue = revenue_amount * weight

                        # Get touchpoint details
                        touchpoint = next(
                            t for t in touchpoints if t["id"] == touchpoint_id
                        )

                        # Update touchpoint with attributed revenue
                        await self._update_touchpoint_attribution(
                            touchpoint_id,
                            attributed_revenue,
                            weight,
                        )

                        # Aggregate by channel
                        channel = touchpoint["channel"]
                        if channel not in attribution_results["channel_attribution"]:
                            attribution_results["channel_attribution"][channel] = 0.0
                        attribution_results["channel_attribution"][channel] += (
                            attributed_revenue
                        )

                        # Aggregate by campaign
                        campaign_id = touchpoint.get("campaign_id")
                        if campaign_id:
                            if (
                                campaign_id
                                not in attribution_results["campaign_attribution"]
                            ):
                                attribution_results["campaign_attribution"][
                                    campaign_id
                                ] = 0.0
                            attribution_results["campaign_attribution"][
                                campaign_id
                            ] += attributed_revenue

                        # Store touchpoint attribution
                        if (
                            touchpoint_id
                            not in attribution_results["touchpoint_attribution"]
                        ):
                            attribution_results["touchpoint_attribution"][
                                touchpoint_id
                            ] = {
                                "revenue": 0.0,
                                "weight": 0.0,
                                "channel": channel,
                                "source": touchpoint.get("source", "unknown"),
                            }
                        attribution_results["touchpoint_attribution"][touchpoint_id][
                            "revenue"
                        ] += attributed_revenue
                        attribution_results["touchpoint_attribution"][touchpoint_id][
                            "weight"
                        ] += weight

                    # Create conversion-touchpoint relationships in database
                    await self._create_attribution_relationships(
                        revenue_event["conversion_id"]
                        if revenue_event.get("conversion_id")
                        else None,
                        attribution_weights,
                        revenue_amount,
                    )

                    # Mark revenue event as attributed
                    await self._mark_revenue_attributed(
                        revenue_event["id"],
                        attribution_weights,
                    )

                    attribution_results["revenue_events_processed"] += 1
                    attribution_results["total_revenue_attributed"] += revenue_amount

                    logger.info(
                        f"Attributed ${revenue_amount:.2f} for revenue event {revenue_event['id']}",
                    )

                except Exception as revenue_error:
                    error_msg = f"Error processing revenue event {revenue_event.get('id')}: {revenue_error!s}"
                    attribution_results["errors"].append(error_msg)
                    logger.error(error_msg)

            # Calculate attribution insights
            insights = await self._calculate_attribution_insights(
                workspace_id,
                attribution_results,
                lookback_days,
            )
            attribution_results["insights"] = insights

            # Update GHL campaigns with attribution data
            if attribution_options.get("update_ghl_campaigns", True):
                await self._update_ghl_campaigns_with_attribution(
                    workspace_id,
                    attribution_results["campaign_attribution"],
                )

            # Setup automated attribution if not exists
            if attribution_options.get("setup_automation", True):
                await self._setup_attribution_automation(
                    workspace_id,
                    attribution_options,
                )

            # Update metrics
            self.automation_metrics["revenue_attributed"] = attribution_results[
                "total_revenue_attributed"
            ]

            return {
                "success": True,
                "attribution_results": attribution_results,
                "automation_active": True,
                "next_attribution_at": datetime.now(UTC) + timedelta(hours=6),
            }

        except Exception as e:
            logger.error(f"Error tracking revenue attribution: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    @tool
    async def calculate_customer_lifetime_value(
        self, workspace_id: str, clv_options: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        """
        Calculates and tracks Customer Lifetime Value (CLV) using predictive
        analytics, historical data, and behavioral patterns.

        Args:
            workspace_id: Workspace identifier
            clv_options: Configuration for CLV calculation

        Returns:
            Dict containing CLV calculation results and insights

        """
        try:
            clv_options = clv_options or {}

            # Validate workspace
            workspace = await self._validate_workspace(workspace_id)
            if not workspace:
                return {"success": False, "error": "Invalid workspace"}

            # Get customer data for CLV calculation
            calculation_period = clv_options.get("calculation_period_days", 365)
            customers = await self._fetch_customers_for_clv(
                workspace_id,
                calculation_period,
            )

            clv_results = {
                "customers_processed": 0,
                "clv_calculated": 0,
                "total_predicted_clv": 0.0,
                "average_clv": 0.0,
                "clv_segments": {},
                "top_value_customers": [],
                "at_risk_customers": [],
                "errors": [],
            }

            # Initialize CLV model
            clv_model = await self._initialize_clv_model(workspace_id, clv_options)

            # Process each customer
            for customer in customers:
                try:
                    # Calculate individual CLV
                    customer_clv = await self._calculate_individual_clv(
                        customer,
                        clv_model,
                        calculation_period,
                    )

                    if customer_clv["success"]:
                        clv_value = customer_clv["clv"]

                        # Store CLV in database
                        await self._store_customer_clv(
                            workspace_id,
                            customer["id"],
                            clv_value,
                            customer_clv["components"],
                        )

                        # Update GHL contact with CLV data
                        if customer.get("ghl_contact_id"):
                            await self._update_ghl_contact_clv(
                                customer["ghl_contact_id"],
                                clv_value,
                            )

                        clv_results["clv_calculated"] += 1
                        clv_results["total_predicted_clv"] += clv_value

                        # Segment customers by CLV
                        clv_segment = self._determine_clv_segment(clv_value)
                        if clv_segment not in clv_results["clv_segments"]:
                            clv_results["clv_segments"][clv_segment] = []
                        clv_results["clv_segments"][clv_segment].append(
                            {"customer_id": customer["id"], "clv": clv_value},
                        )

                        # Identify top value customers
                        if clv_value > clv_options.get("high_value_threshold", 1000.0):
                            clv_results["top_value_customers"].append(
                                {
                                    "customer_id": customer["id"],
                                    "email": customer.get("email"),
                                    "clv": clv_value,
                                    "components": customer_clv["components"],
                                },
                            )

                        # Identify at-risk customers
                        if customer_clv.get("churn_risk", 0) > 0.7:
                            clv_results["at_risk_customers"].append(
                                {
                                    "customer_id": customer["id"],
                                    "email": customer.get("email"),
                                    "clv": clv_value,
                                    "churn_risk": customer_clv["churn_risk"],
                                },
                            )

                        logger.info(
                            f"Calculated CLV ${clv_value:.2f} for customer {customer['id']}",
                        )

                    clv_results["customers_processed"] += 1

                except Exception as customer_error:
                    error_msg = f"Error calculating CLV for customer {customer.get('id')}: {customer_error!s}"
                    clv_results["errors"].append(error_msg)
                    logger.error(error_msg)

            # Calculate average CLV
            if clv_results["clv_calculated"] > 0:
                clv_results["average_clv"] = (
                    clv_results["total_predicted_clv"] / clv_results["clv_calculated"]
                )

            # Sort top value customers by CLV
            clv_results["top_value_customers"].sort(
                key=lambda x: x["clv"],
                reverse=True,
            )
            clv_results["top_value_customers"] = clv_results["top_value_customers"][
                :10
            ]  # Top 10

            # Generate CLV insights and recommendations
            clv_insights = await self._generate_clv_insights(
                workspace_id,
                clv_results,
                clv_options,
            )

            # Setup CLV monitoring automation
            if clv_options.get("setup_automation", True):
                await self._setup_clv_monitoring_automation(workspace_id, clv_options)

            # Update metrics
            self.automation_metrics["clv_calculated"] = clv_results["clv_calculated"]
            increment_counter("customer_clv_calculated", clv_results["clv_calculated"])

            return {
                "success": True,
                "clv_results": clv_results,
                "insights": clv_insights,
                "automation_active": True,
                "next_calculation_at": datetime.now(UTC) + timedelta(days=7),
            }

        except Exception as e:
            logger.error(f"Error calculating customer lifetime value: {e}")
            capture_exception(e)
            return {"success": False, "error": str(e)}

    # Conversion Helper Methods
    async def _validate_workspace(self, workspace_id: str) -> Dict | None:
        """Validate workspace exists and is accessible"""
        try:
            # This would typically query the workspace from database
            return {"id": workspace_id, "valid": True} if workspace_id else None
        except Exception as e:
            logger.error(f"Error validating workspace: {e}")
            return None

    async def _fetch_recent_form_submissions(
        self,
        workspace_id: str,
        lookback_hours: int,
    ) -> List[Dict]:
        """Fetch recent form submissions from GHL"""
        try:
            # This would fetch form submissions from GHL API or database
            # For now, return empty list
            return []
        except Exception as e:
            logger.error(f"Error fetching form submissions: {e}")
            return []

    async def _submission_already_processed(self, submission_id: str) -> bool:
        """Check if form submission already processed."""
        try:
            # This would check database for processed submissions
            return False
        except Exception as e:
            logger.error(f"Error checking submission status: {e}")
            return True

    async def _normalize_form_data(self, submission: dict) -> Dict:
        """Normalize form submission data"""
        try:
            return {
                "email": submission.get("email"),
                "phone": submission.get("phone"),
                "name": submission.get("name")
                or f"{submission.get('first_name', '')} {submission.get('last_name', '')}".strip(),
                "company": submission.get("company"),
                "form_fields": submission.get("fields", {}),
            }
        except Exception as e:
            logger.error(f"Error normalizing form data: {e}")
            return {}

    async def _find_or_create_visitor(
        self, workspace_id: str, normalized_data: dict
    ) -> Dict:
        """Find or create visitor record"""
        try:
            # This would find or create visitor in database
            return {"id": "visitor_123", "email": normalized_data.get("email")}
        except Exception as e:
            logger.error(f"Error finding/creating visitor: {e}")
            return {"id": "unknown"}

    def _determine_clv_segment(self, clv_value: float) -> str:
        """Determine CLV segment for customer."""
        if clv_value >= 2000:
            return "high_value"
        elif clv_value >= 500:
            return "medium_value"
        else:
            return "low_value"
