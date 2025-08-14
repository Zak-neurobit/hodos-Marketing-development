"""Tests for billing API endpoints."""
import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from httpx import AsyncClient

from tests.base import APITestBase, TestDataFactory


class TestBillingAPI(APITestBase):
    """Test billing and subscription endpoints."""
    
    @pytest.fixture
    async def workspace(self, test_user):
        """Create a test workspace."""
        return await self.create_test_workspace(test_user)
    
    @pytest.fixture
    async def payment_method_data(self):
        """Get payment method test data."""
        return TestDataFactory.billing_data()["payment_method"]
    
    @pytest.fixture
    async def subscription_data(self, workspace):
        """Get subscription test data."""
        return {
            "workspace_id": str(workspace.id),
            "plan": "professional",
            "billing_cycle": "monthly"
        }
    
    async def test_get_subscription_plans(self, auth_headers):
        """Test getting available subscription plans."""
        response = await self.client.get(
            "/api/billing/plans",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "plans" in data
        assert len(data["plans"]) > 0
        
        # Check plan structure
        plan = data["plans"][0]
        assert "id" in plan
        assert "name" in plan
        assert "description" in plan
        assert "features" in plan
        assert "pricing" in plan
        
        pricing = plan["pricing"]
        assert "monthly" in pricing
        assert "yearly" in pricing
        assert "currency" in pricing
    
    async def test_create_subscription(self, auth_headers, workspace, subscription_data, payment_method_data):
        """Test creating a subscription."""
        # Add payment method first
        payment_response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **payment_method_data
            },
            headers=auth_headers
        )
        payment_method = self.assert_response_ok(payment_response, 201)
        
        # Create subscription
        subscription_data["payment_method_id"] = payment_method["id"]
        
        response = await self.client.post(
            "/api/billing/subscriptions",
            json=subscription_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert data["workspace_id"] == subscription_data["workspace_id"]
        assert data["plan"] == subscription_data["plan"]
        assert data["status"] == "active"
        assert "subscription_id" in data
        assert "current_period_start" in data
        assert "current_period_end" in data
    
    async def test_get_current_subscription(self, auth_headers, workspace):
        """Test getting current subscription details."""
        response = await self.client.get(
            f"/api/billing/subscriptions/current?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "subscription_id" in data
        assert "plan" in data
        assert "status" in data
        assert "billing_cycle" in data
        assert "current_usage" in data
        assert "limits" in data
    
    async def test_upgrade_subscription(self, auth_headers, workspace, subscription_data, payment_method_data):
        """Test upgrading subscription plan."""
        # Create initial subscription
        payment_response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **payment_method_data
            },
            headers=auth_headers
        )
        payment_method = self.assert_response_ok(payment_response, 201)
        
        subscription_data["payment_method_id"] = payment_method["id"]
        subscription_data["plan"] = "starter"
        
        create_response = await self.client.post(
            "/api/billing/subscriptions",
            json=subscription_data,
            headers=auth_headers
        )
        subscription = self.assert_response_ok(create_response, 201)
        
        # Upgrade to professional
        upgrade_data = {
            "new_plan": "professional",
            "effective_date": "immediately"
        }
        
        response = await self.client.post(
            f"/api/billing/subscriptions/{subscription['subscription_id']}/upgrade",
            json=upgrade_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["plan"] == "professional"
        assert "proration_amount" in data
        assert "upgrade_effective_date" in data
    
    async def test_cancel_subscription(self, auth_headers, workspace, subscription_data, payment_method_data):
        """Test canceling subscription."""
        # Create subscription
        payment_response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **payment_method_data
            },
            headers=auth_headers
        )
        payment_method = self.assert_response_ok(payment_response, 201)
        
        subscription_data["payment_method_id"] = payment_method["id"]
        
        create_response = await self.client.post(
            "/api/billing/subscriptions",
            json=subscription_data,
            headers=auth_headers
        )
        subscription = self.assert_response_ok(create_response, 201)
        
        # Cancel subscription
        cancel_data = {
            "reason": "too_expensive",
            "feedback": "The pricing is too high for our needs",
            "cancel_at_period_end": True
        }
        
        response = await self.client.post(
            f"/api/billing/subscriptions/{subscription['subscription_id']}/cancel",
            json=cancel_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["status"] == "canceled"
        assert data["cancel_at_period_end"] == True
        assert "canceled_at" in data
    
    async def test_payment_methods(self, auth_headers, workspace, payment_method_data):
        """Test payment method management."""
        # Add payment method
        response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **payment_method_data
            },
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert "id" in data
        assert data["type"] == "card"
        assert "last4" in data
        assert data["is_default"] == True
        
        # List payment methods
        response = await self.client.get(
            f"/api/billing/payment-methods?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert len(data["payment_methods"]) >= 1
        
        # Update default payment method
        new_payment_data = payment_method_data.copy()
        new_payment_data["card_number"] = "5555555555554444"
        
        response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **new_payment_data
            },
            headers=auth_headers
        )
        new_payment = self.assert_response_ok(response, 201)
        
        response = await self.client.patch(
            f"/api/billing/payment-methods/{new_payment['id']}/set-default",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["is_default"] == True
    
    async def test_billing_history(self, auth_headers, workspace):
        """Test getting billing history."""
        response = await self.client.get(
            f"/api/billing/history?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        self.assert_paginated_response(data)
        
        if data["items"]:
            invoice = data["items"][0]
            assert "invoice_id" in invoice
            assert "amount" in invoice
            assert "currency" in invoice
            assert "status" in invoice
            assert "created_at" in invoice
            assert "line_items" in invoice
    
    async def test_download_invoice(self, auth_headers, workspace):
        """Test downloading invoice."""
        # Get billing history first
        history_response = await self.client.get(
            f"/api/billing/history?workspace_id={workspace.id}",
            headers=auth_headers
        )
        history_data = self.assert_response_ok(history_response)
        
        if history_data["items"]:
            invoice_id = history_data["items"][0]["invoice_id"]
            
            # Download invoice
            response = await self.client.get(
                f"/api/billing/invoices/{invoice_id}/download",
                headers=auth_headers
            )
            
            assert response.status_code == 200
            assert response.headers["content-type"] == "application/pdf"
    
    async def test_usage_tracking(self, auth_headers, workspace):
        """Test usage tracking and limits."""
        response = await self.client.get(
            f"/api/billing/usage?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "current_period" in data
        assert "usage_metrics" in data
        assert "limits" in data
        assert "overage_charges" in data
        
        usage = data["usage_metrics"]
        assert "api_calls" in usage
        assert "campaigns_created" in usage
        assert "ai_content_generated" in usage
        assert "storage_gb" in usage
    
    async def test_usage_alerts(self, auth_headers, workspace):
        """Test usage alert configuration."""
        alert_config = {
            "workspace_id": str(workspace.id),
            "alerts": [
                {
                    "metric": "api_calls",
                    "threshold_percentage": 80,
                    "notification_email": "admin@example.com"
                },
                {
                    "metric": "ai_content_generated",
                    "threshold_percentage": 90,
                    "notification_webhook": "https://example.com/webhooks/usage"
                }
            ]
        }
        
        response = await self.client.post(
            "/api/billing/usage-alerts",
            json=alert_config,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert len(data["alerts"]) == 2
        assert data["alerts"][0]["status"] == "active"
    
    async def test_payment_validation(self, auth_headers, workspace):
        """Test payment method validation."""
        # Invalid card number
        invalid_payment = TestDataFactory.billing_data()["payment_method"].copy()
        invalid_payment["card_number"] = "1234567890123456"
        
        response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **invalid_payment
            },
            headers=auth_headers
        )
        
        self.assert_error_response(response, 400, "Invalid card number")
        
        # Expired card
        invalid_payment = TestDataFactory.billing_data()["payment_method"].copy()
        invalid_payment["exp_year"] = 2020
        
        response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(workspace.id),
                **invalid_payment
            },
            headers=auth_headers
        )
        
        self.assert_error_response(response, 400, "Card has expired")
    
    async def test_billing_tax_calculation(self, auth_headers, workspace):
        """Test tax calculation for billing."""
        tax_info = {
            "workspace_id": str(workspace.id),
            "tax_id": "EU123456789",
            "tax_type": "eu_vat",
            "country": "DE"
        }
        
        response = await self.client.post(
            "/api/billing/tax-info",
            json=tax_info,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "tax_rate" in data
        assert "tax_exempt" in data
        assert "validation_status" in data
    
    async def test_billing_credits(self, auth_headers, workspace):
        """Test billing credits and promotions."""
        response = await self.client.get(
            f"/api/billing/credits?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "total_credits" in data
        assert "credits_history" in data
        assert "active_promotions" in data
        
        # Apply promo code
        promo_data = {
            "workspace_id": str(workspace.id),
            "promo_code": "WELCOME50"
        }
        
        response = await self.client.post(
            "/api/billing/apply-promo",
            json=promo_data,
            headers=auth_headers
        )
        
        if response.status_code == 200:
            data = self.assert_response_ok(response)
            assert "credits_added" in data
            assert "promo_details" in data
    
    async def test_spending_limits(self, auth_headers, workspace):
        """Test spending limit configuration."""
        spending_limit = {
            "workspace_id": str(workspace.id),
            "monthly_limit": 5000.00,
            "alert_threshold": 0.8,
            "auto_pause_campaigns": True,
            "notification_emails": ["finance@example.com"]
        }
        
        response = await self.client.post(
            "/api/billing/spending-limits",
            json=spending_limit,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert data["monthly_limit"] == 5000.00
        assert data["alert_threshold"] == 0.8
        assert data["auto_pause_campaigns"] == True
    
    async def test_billing_webhooks(self, auth_headers, workspace):
        """Test billing webhook configuration."""
        webhook_config = {
            "workspace_id": str(workspace.id),
            "url": "https://example.com/webhooks/billing",
            "events": [
                "invoice.created",
                "invoice.payment_failed",
                "subscription.updated",
                "usage.limit_exceeded"
            ],
            "secret": "webhook_secret_456"
        }
        
        response = await self.client.post(
            "/api/billing/webhooks",
            json=webhook_config,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert "webhook_id" in data
        assert data["status"] == "active"
        assert len(data["events"]) == 4
    
    async def test_billing_export(self, auth_headers, workspace):
        """Test billing data export."""
        export_request = {
            "workspace_id": str(workspace.id),
            "date_range": {
                "start": (datetime.utcnow() - timedelta(days=365)).isoformat(),
                "end": datetime.utcnow().isoformat()
            },
            "format": "csv",
            "include_details": True
        }
        
        response = await self.client.post(
            "/api/billing/export",
            json=export_request,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 202)
        assert "export_id" in data
        assert "status" in data
        assert data["status"] == "processing"
    
    async def test_payment_retry_logic(self, auth_headers, workspace):
        """Test payment retry configuration."""
        retry_config = {
            "workspace_id": str(workspace.id),
            "max_retry_attempts": 3,
            "retry_schedule": [1, 3, 7],  # Days between retries
            "email_on_failure": True,
            "auto_downgrade_on_final_failure": True
        }
        
        response = await self.client.post(
            "/api/billing/payment-retry-config",
            json=retry_config,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["max_retry_attempts"] == 3
        assert data["retry_schedule"] == [1, 3, 7]