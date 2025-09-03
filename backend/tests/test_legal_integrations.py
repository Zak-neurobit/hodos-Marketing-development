"""Comprehensive tests for Legal Practice Management Software Integrations.

Tests all major components:
- Legal software integration models and validation
- Clio integration service functionality
- MyCase integration service functionality
- PracticePanther integration service functionality
- TimeSolv integration service functionality
- Universal legal software connector
- API endpoints for integration management
- Data synchronization and conflict resolution
- Error handling and recovery
"""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from api.legal_integrations import router
from models.law_firm import Client, LawFirm, Matter
from models.legal_software_integration import (
    ConflictResolution,
    DataType,
    IntegrationStatus,
    LegalSoftwareIntegration,
    LegalSoftwareSyncConfig,
    LegalSoftwareSyncLog,
    LegalSoftwareType,
    SyncDirection,
)
from services.clio_integration_service import (
    ClioAPIException,
    ClioIntegrationService,
)
from services.mycase_integration_service import (
    MyCaseAPIException,
    MyCaseIntegrationService,
)
from services.practice_panther_integration_service import (
    PracticePantherAPIException,
    PracticePantherIntegrationService,
)
from services.timesolv_integration_service import (
    TimeSolvAPIException,
    TimeSolvIntegrationService,
)
from services.universal_legal_connector import (
    UniversalLegalConnector,
    UniversalLegalConnectorException,
)


class TestLegalIntegrationModels:
    """Test legal software integration models."""

    def test_legal_software_integration_creation(self):
        """Test creating a legal software integration record."""
        firm_id = uuid4()
        
        integration = LegalSoftwareIntegration(
            firm_id=firm_id,
            software_type=LegalSoftwareType.CLIO,
            integration_name="Test Clio Integration",
            description="Test integration for Clio",
            api_base_url="https://app.clio.com/api/v4",
            api_version="v4",
            auth_type="oauth2",
            client_id="test_client_id",
            client_secret="test_client_secret",
            status=IntegrationStatus.PENDING,
        )
        
        assert integration.firm_id == firm_id
        assert integration.software_type == LegalSoftwareType.CLIO
        assert integration.status == IntegrationStatus.PENDING
        assert integration.is_active is True

    def test_sync_config_validation(self):
        """Test sync configuration validation."""
        integration_id = uuid4()
        
        config = LegalSoftwareSyncConfig(
            integration_id=integration_id,
            data_type=DataType.CLIENTS,
            sync_direction=SyncDirection.BIDIRECTIONAL,
            conflict_resolution=ConflictResolution.MANUAL_REVIEW,
            batch_size=50,
        )
        
        assert config.data_type == DataType.CLIENTS
        assert config.sync_direction == SyncDirection.BIDIRECTIONAL
        assert config.is_enabled is True
        assert config.batch_size == 50

    def test_sync_log_creation(self):
        """Test creating sync log entries."""
        integration_id = uuid4()
        sync_session_id = uuid4()
        
        log_entry = LegalSoftwareSyncLog(
            integration_id=integration_id,
            sync_session_id=sync_session_id,
            data_type=DataType.CLIENTS,
            operation="create",
            direction="from_legal_software",
            hodos_record_id=str(uuid4()),
            legal_software_record_id="clio_123",
            record_data={"name": "Test Client"},
            status="success",
        )
        
        assert log_entry.status == "success"
        assert log_entry.data_type == DataType.CLIENTS
        assert log_entry.operation == "create"


class TestClioIntegrationService:
    """Test Clio integration service functionality."""

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def clio_service(self):
        """Create Clio integration service instance."""
        return ClioIntegrationService()

    @pytest.mark.asyncio
    async def test_setup_integration_success(self, clio_service, mock_db_session):
        """Test successful Clio integration setup."""
        firm_id = uuid4()
        
        with patch.object(mock_db_session, 'execute') as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = None  # No existing integration
            
            result = await clio_service.setup_integration(
                firm_id=firm_id,
                client_id="test_client_id",
                client_secret="test_client_secret",
                redirect_uri="https://example.com/callback",
                db=mock_db_session,
            )
            
            assert result["success"] is True
            assert "authorization_url" in result
            assert "integration_id" in result

    @pytest.mark.asyncio
    async def test_setup_integration_duplicate_error(self, clio_service, mock_db_session):
        """Test error when trying to setup duplicate integration."""
        firm_id = uuid4()
        
        # Mock existing integration
        existing_integration = MagicMock()
        with patch.object(mock_db_session, 'execute') as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = existing_integration
            
            with pytest.raises(ClioAPIException, match="already exists"):
                await clio_service.setup_integration(
                    firm_id=firm_id,
                    client_id="test_client_id",
                    client_secret="test_client_secret",
                    redirect_uri="https://example.com/callback",
                    db=mock_db_session,
                )

    @pytest.mark.asyncio
    async def test_oauth_completion_success(self, clio_service, mock_db_session):
        """Test successful OAuth completion."""
        integration_id = uuid4()
        mock_integration = MagicMock()
        
        with patch.object(mock_db_session, 'execute') as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_integration
            
            with patch.object(clio_service.http_client, 'post') as mock_post:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "access_token": "test_token",
                    "refresh_token": "test_refresh_token",
                    "expires_in": 3600,
                }
                mock_post.return_value = mock_response
                
                with patch.object(clio_service, '_test_connection') as mock_test:
                    mock_test.return_value = {"success": True}
                    
                    result = await clio_service.complete_oauth_flow(
                        integration_id=integration_id,
                        authorization_code="test_code",
                        redirect_uri="https://example.com/callback",
                        db=mock_db_session,
                    )
                    
                    assert result["success"] is True
                    assert result["ready_for_sync"] is True

    @pytest.mark.asyncio
    async def test_client_sync_success(self, clio_service, mock_db_session):
        """Test successful client synchronization."""
        integration_id = uuid4()
        mock_integration = MagicMock()
        mock_integration.id = integration_id
        mock_integration.status = IntegrationStatus.ACTIVE
        mock_integration.access_token = "test_token"
        mock_integration.firm_id = uuid4()
        
        # Mock sync configuration
        mock_config = MagicMock()
        mock_config.data_type = DataType.CLIENTS
        mock_config.is_enabled = True
        mock_config.sync_direction = SyncDirection.FROM_LEGAL_SOFTWARE
        mock_integration.sync_configurations = [mock_config]
        
        with patch.object(mock_db_session, 'execute') as mock_execute:
            mock_execute.return_value.scalar_one_or_none.return_value = mock_integration
            
            with patch.object(clio_service, '_fetch_clio_clients') as mock_fetch:
                mock_fetch.return_value = [
                    {
                        "id": "clio_123",
                        "first_name": "John",
                        "last_name": "Doe",
                        "primary_email_address": "john@example.com",
                    }
                ]
                
                with patch.object(clio_service, '_process_clio_client') as mock_process:
                    result = await clio_service.sync_clients(
                        integration_id=integration_id,
                        db=mock_db_session,
                    )
                    
                    assert result["success"] is True
                    assert result["records_processed"] == 1
                    mock_process.assert_called_once()

    @pytest.mark.asyncio
    async def test_data_mapping(self, clio_service):
        """Test Clio data mapping functionality."""
        clio_client_data = {
            "id": "clio_123",
            "first_name": "John",
            "last_name": "Doe",
            "primary_email_address": "john@example.com",
            "primary_phone_number": "555-1234",
            "company": "Test Company",
            "type": "Person",
        }
        
        mapped_data = clio_service._map_clio_client_to_hodos(clio_client_data)
        
        assert mapped_data["first_name"] == "John"
        assert mapped_data["last_name"] == "Doe"
        assert mapped_data["email"] == "john@example.com"
        assert mapped_data["phone"] == "555-1234"
        assert mapped_data["business_name"] == "Test Company"
        assert "client_number" in mapped_data


class TestMyCase Integration Service:
    """Test MyCase integration service functionality."""

    @pytest.fixture
    def mycase_service(self):
        """Create MyCase integration service instance."""
        return MyCaseIntegrationService()

    @pytest.mark.asyncio
    async def test_setup_integration(self, mycase_service):
        """Test MyCase integration setup."""
        mock_db = AsyncMock()
        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        
        result = await mycase_service.setup_integration(
            firm_id=uuid4(),
            client_id="test_client",
            client_secret="test_secret",
            redirect_uri="https://example.com/callback",
            db=mock_db,
        )
        
        assert result["success"] is True
        assert "requirements" in result

    @pytest.mark.asyncio
    async def test_connection_test(self, mycase_service):
        """Test MyCase connection testing."""
        mock_integration = MagicMock()
        mock_integration.access_token = "test_token"
        
        with patch.object(mycase_service.http_client, 'get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "user": {"id": 1, "name": "Test User"},
                "firm": {"id": 1, "name": "Test Firm"},
            }
            mock_get.return_value = mock_response
            
            result = await mycase_service._test_connection(mock_integration)
            
            assert result["success"] is True
            assert "user_info" in result
            assert "firm_info" in result


class TestPracticePantherIntegrationService:
    """Test PracticePanther integration service functionality."""

    @pytest.fixture
    def pp_service(self):
        """Create PracticePanther integration service instance."""
        return PracticePantherIntegrationService()

    @pytest.mark.asyncio
    async def test_cloudflare_handling(self, pp_service):
        """Test PracticePanther Cloudflare protection handling."""
        mock_integration = MagicMock()
        mock_integration.access_token = "test_token"
        mock_integration.custom_params = {"subdomain": "test"}
        
        with patch.object(pp_service.http_client, 'get') as mock_get:
            # Simulate Cloudflare protection
            mock_response = MagicMock()
            mock_response.status_code = 403
            mock_get.return_value = mock_response
            
            result = await pp_service._test_connection(mock_integration)
            
            assert result["success"] is False
            assert "cloudflare_detected" in result

    @pytest.mark.asyncio
    async def test_contact_mapping(self, pp_service):
        """Test PracticePanther contact data mapping."""
        pp_contact_data = {
            "id": "pp_123",
            "first_name": "Jane",
            "last_name": "Smith",
            "email": "jane@example.com",
            "phone": "555-5678",
            "company": "Smith Law Firm",
            "active": True,
        }
        
        mapped_data = pp_service._map_practicepanther_contact_to_hodos(pp_contact_data)
        
        assert mapped_data["first_name"] == "Jane"
        assert mapped_data["last_name"] == "Smith"
        assert mapped_data["email"] == "jane@example.com"
        assert mapped_data["is_active"] is True
        assert mapped_data["client_number"] == "PP-pp_123"


class TestTimeSolvIntegrationService:
    """Test TimeSolv integration service functionality."""

    @pytest.fixture
    def timesolv_service(self):
        """Create TimeSolv integration service instance."""
        return TimeSolvIntegrationService()

    @pytest.mark.asyncio
    async def test_time_entry_mapping(self, timesolv_service):
        """Test TimeSolv time entry data mapping."""
        timesolv_entry = {
            "id": "ts_123",
            "date": "2024-01-15T00:00:00Z",
            "hours": 2.5,
            "rate": 250.00,
            "description": "Client consultation",
            "billable": True,
            "activity_code": "CONSULT",
        }
        
        mapped_data = timesolv_service._map_timesolv_time_entry_to_hodos(timesolv_entry)
        
        assert mapped_data["hours"] == 2.5
        assert mapped_data["hourly_rate"] == 250.00
        assert mapped_data["description"] == "Client consultation"
        assert mapped_data["is_billable"] is True
        assert mapped_data["billed_amount"] == 625.00  # 2.5 * 250

    @pytest.mark.asyncio
    async def test_billing_analysis(self, timesolv_service):
        """Test TimeSolv billing data analysis."""
        mock_db = AsyncMock()
        firm_id = uuid4()
        
        result = await timesolv_service._analyze_billing_data(firm_id, mock_db)
        
        assert "total_billable_hours" in result
        assert "utilization_rate" in result
        assert "recommendations" in result


class TestUniversalLegalConnector:
    """Test Universal Legal Connector functionality."""

    @pytest.fixture
    def connector(self):
        """Create Universal Legal Connector instance."""
        return UniversalLegalConnector()

    @pytest.mark.asyncio
    async def test_software_discovery(self, connector):
        """Test legal software discovery functionality."""
        api_endpoint = "https://api.example.com/v1"
        auth_headers = {"Authorization": "Bearer test_token"}
        
        with patch.object(connector.http_client, 'get') as mock_get:
            # Mock Clio response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "data": {"user": {"id": 1}},
                "etag": "test_etag",
            }
            mock_get.return_value = mock_response
            
            result = await connector.discover_legal_software(api_endpoint, auth_headers)
            
            assert result["software_detected"] == LegalSoftwareType.CLIO
            assert "api_version" in result

    @pytest.mark.asyncio
    async def test_integration_setup_routing(self, connector):
        """Test integration setup routing to correct service."""
        mock_db = AsyncMock()
        firm_id = uuid4()
        
        with patch.object(ClioIntegrationService, 'setup_integration') as mock_setup:
            mock_setup.return_value = {"success": True}
            
            result = await connector.setup_integration(
                firm_id=firm_id,
                software_type=LegalSoftwareType.CLIO,
                integration_config={
                    "client_id": "test_client",
                    "client_secret": "test_secret",
                },
                db=mock_db,
            )
            
            assert result["success"] is True
            mock_setup.assert_called_once()

    @pytest.mark.asyncio
    async def test_data_integrity_validation(self, connector):
        """Test data integrity validation."""
        mock_db = AsyncMock()
        integration_id = uuid4()
        
        # Mock integration
        mock_integration = MagicMock()
        mock_db.execute.return_value.scalar_one_or_none.return_value = mock_integration
        
        # Mock sync logs
        mock_logs = [
            MagicMock(status="success"),
            MagicMock(status="success"),
            MagicMock(status="error", error_message="Rate limit exceeded"),
        ]
        mock_db.execute.return_value.scalars.return_value.all.return_value = mock_logs
        
        result = await connector.validate_data_integrity(integration_id, mock_db)
        
        assert result["total_operations"] == 3
        assert result["success_rate"] == 200/3  # 2 successes out of 3
        assert result["error_rate"] == 100/3   # 1 error out of 3
        assert len(result["recommendations"]) > 0

    def test_error_recommendation_system(self, connector):
        """Test error message to recommendation mapping."""
        # Test rate limit error
        recommendation = connector._get_error_recommendation("Rate limit exceeded")
        assert "reduce sync frequency" in recommendation.lower()
        
        # Test authentication error
        recommendation = connector._get_error_recommendation("Authentication failed")
        assert "authentication tokens" in recommendation.lower()
        
        # Test timeout error
        recommendation = connector._get_error_recommendation("Request timeout")
        assert "timeout" in recommendation.lower()


class TestLegalIntegrationsAPI:
    """Test Legal Integrations API endpoints."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        from fastapi import FastAPI
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/api/v1/legal-integrations/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "supported_software" in data
        assert "supported_data_types" in data

    @patch('api.legal_integrations.get_current_user')
    @patch('api.legal_integrations.get_db')
    def test_list_integrations(self, mock_db, mock_user, client):
        """Test listing integrations endpoint."""
        # Mock user
        mock_user.return_value = MagicMock(id=uuid4(), firm_id=uuid4())
        
        # Mock database response
        mock_integrations = [
            MagicMock(
                id=uuid4(),
                software_type="clio",
                integration_name="Test Clio",
                status="active",
                sync_configurations=[],
                created_at=datetime.now(UTC),
                last_successful_sync=None,
                last_error=None,
                error_count=0,
            )
        ]
        mock_db.return_value.execute.return_value.scalars.return_value.all.return_value = mock_integrations
        
        response = client.get("/api/v1/legal-integrations/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["integrations"]) == 1

    @patch('api.legal_integrations.get_current_user')
    @patch('api.legal_integrations.UniversalLegalConnector')
    def test_setup_integration(self, mock_connector_class, mock_user, client):
        """Test integration setup endpoint."""
        # Mock user
        mock_user.return_value = MagicMock(id=uuid4(), firm_id=uuid4())
        
        # Mock connector
        mock_connector = AsyncMock()
        mock_connector.setup_integration.return_value = {"success": True}
        mock_connector_class.return_value.__aenter__.return_value = mock_connector
        
        request_data = {
            "software_type": "clio",
            "integration_name": "Test Clio Integration",
            "client_id": "test_client",
            "client_secret": "test_secret",
            "redirect_uri": "https://example.com/callback",
        }
        
        response = client.post("/api/v1/legal-integrations/setup", json=request_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["success"] is True


class TestErrorHandlingAndRecovery:
    """Test error handling and recovery mechanisms."""

    @pytest.mark.asyncio
    async def test_network_error_handling(self):
        """Test handling of network errors during sync."""
        service = ClioIntegrationService()
        
        with patch.object(service.http_client, 'get', side_effect=Exception("Network error")):
            with pytest.raises(ClioAPIException):
                await service._test_connection(MagicMock(access_token="test"))

    @pytest.mark.asyncio
    async def test_token_refresh_mechanism(self):
        """Test automatic token refresh."""
        service = ClioIntegrationService()
        mock_integration = MagicMock()
        mock_integration.token_expires_at = datetime.now(UTC) + timedelta(minutes=2)  # Expires soon
        mock_integration.refresh_token = "refresh_token"
        
        mock_db = AsyncMock()
        
        with patch.object(service.http_client, 'post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "access_token": "new_token",
                "expires_in": 3600,
            }
            mock_post.return_value = mock_response
            
            result = await service._refresh_token_if_needed(mock_integration, mock_db)
            assert result is True
            mock_post.assert_called_once()

    @pytest.mark.asyncio
    async def test_data_conflict_detection(self):
        """Test data conflict detection and resolution."""
        connector = UniversalLegalConnector()
        
        # Test conflict detection logic would go here
        # This would involve comparing timestamps, checksums, or other conflict indicators
        pass


class TestPerformanceAndScaling:
    """Test performance and scaling considerations."""

    @pytest.mark.asyncio
    async def test_batch_processing(self):
        """Test batch processing of sync operations."""
        service = ClioIntegrationService()
        
        # Mock large dataset
        large_client_list = [{"id": f"clio_{i}", "name": f"Client {i}"} for i in range(1000)]
        
        with patch.object(service, '_fetch_clio_clients', return_value=large_client_list):
            # Test that batch processing works efficiently
            # This would verify batch size limits are respected
            pass

    @pytest.mark.asyncio
    async def test_rate_limiting(self):
        """Test rate limiting implementation."""
        service = ClioIntegrationService()
        
        # Test rate limiting logic
        # This would verify that API calls respect rate limits
        pass

    @pytest.mark.asyncio
    async def test_concurrent_sync_safety(self):
        """Test that concurrent syncs don't interfere with each other."""
        # Test concurrent sync operations
        # This would verify thread safety and data consistency
        pass


# Integration test helpers
@pytest.fixture
async def setup_test_law_firm():
    """Create test law firm and related data."""
    firm = LawFirm(
        name="Test Law Firm",
        legal_name="Test Law Firm PC",
        practice_areas=["personal_injury", "family_law"],
    )
    return firm


@pytest.fixture
async def setup_test_integration(setup_test_law_firm):
    """Create test integration."""
    firm = await setup_test_law_firm
    
    integration = LegalSoftwareIntegration(
        firm_id=firm.id,
        software_type=LegalSoftwareType.CLIO,
        integration_name="Test Integration",
        status=IntegrationStatus.ACTIVE,
    )
    return integration


# Performance benchmarks
@pytest.mark.performance
class TestPerformanceBenchmarks:
    """Performance benchmarks for legal integrations."""

    @pytest.mark.asyncio
    async def test_sync_performance_1000_records(self):
        """Benchmark syncing 1000 client records."""
        # Performance test implementation
        pass

    @pytest.mark.asyncio
    async def test_concurrent_integration_performance(self):
        """Benchmark concurrent integration performance."""
        # Concurrent performance test implementation
        pass


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])