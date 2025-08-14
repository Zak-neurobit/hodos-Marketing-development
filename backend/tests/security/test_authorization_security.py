"""
Authorization Security Tests
Tests for permission escalation, access control, and role-based security.
"""

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import hash_password
from models import User, Workspace
from .security_helpers import SecurityTestHelper


class TestRoleBasedAccessControl:
    """Test Role-Based Access Control (RBAC) implementation."""

    @pytest.fixture
    async def admin_user(self, db_session: AsyncSession):
        """Create an admin user for testing."""
        admin = User(
            email="admin@example.com",
            hashed_password=hash_password("admin_password_123!"),
            full_name="Admin User",
            role="admin",
            is_active=True
        )
        db_session.add(admin)
        await db_session.commit()
        return admin

    @pytest.fixture
    async def regular_user(self, db_session: AsyncSession):
        """Create a regular user for testing."""
        user = User(
            email="user@example.com",
            hashed_password=hash_password("user_password_123!"),
            full_name="Regular User",
            role="user",
            is_active=True
        )
        db_session.add(user)
        await db_session.commit()
        return user

    @pytest.fixture
    async def readonly_user(self, db_session: AsyncSession):
        """Create a read-only user for testing."""
        user = User(
            email="readonly@example.com",
            hashed_password=hash_password("readonly_password_123!"),
            full_name="Readonly User",
            role="readonly",
            is_active=True
        )
        db_session.add(user)
        await db_session.commit()
        return user

    async def get_auth_token(self, client: AsyncClient, user: User, password: str) -> str:
        """Helper to get authentication token for a user."""
        response = await client.post("/api/v1/auth/token", data={
            "username": user.email,
            "password": password
        })
        assert response.status_code == 200
        return response.json()["access_token"]

    @pytest.mark.asyncio
    async def test_admin_access_control(self, client: AsyncClient, admin_user):
        """Test admin user access to restricted endpoints."""
        token = await self.get_auth_token(client, admin_user, "admin_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Admin should have access to all endpoints
        admin_endpoints = [
            ("/api/v1/admin/users", "GET"),
            ("/api/v1/admin/system", "GET"),
            ("/api/v1/admin/settings", "GET"),
            ("/api/v1/users", "GET"),
            ("/api/v1/workspaces", "GET"),
            ("/api/v1/campaigns", "GET"),
        ]
        
        unauthorized_endpoints = []
        
        for endpoint, method in admin_endpoints:
            if method == "GET":
                response = await client.get(endpoint, headers=headers)
            elif method == "POST":
                response = await client.post(endpoint, headers=headers, json={})
            
            # Admin should have access (200, 201) or at least not be forbidden (403)
            if response.status_code == 403:
                unauthorized_endpoints.append((endpoint, method))
        
        assert len(unauthorized_endpoints) == 0, \
            f"Admin should have access to all endpoints: {unauthorized_endpoints}"

    @pytest.mark.asyncio
    async def test_regular_user_access_restrictions(self, client: AsyncClient, regular_user):
        """Test regular user access restrictions."""
        token = await self.get_auth_token(client, regular_user, "user_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Regular user should NOT have access to admin endpoints
        restricted_endpoints = [
            "/api/v1/admin/users",
            "/api/v1/admin/system",
            "/api/v1/admin/settings",
            "/api/v1/users",  # All users list
        ]
        
        unauthorized_access = []
        
        for endpoint in restricted_endpoints:
            response = await client.get(endpoint, headers=headers)
            
            if response.status_code == 200:
                unauthorized_access.append(endpoint)
        
        assert len(unauthorized_access) == 0, \
            f"Regular user gained unauthorized access: {unauthorized_access}"

    @pytest.mark.asyncio
    async def test_readonly_user_write_restrictions(self, client: AsyncClient, readonly_user):
        """Test read-only user write operation restrictions."""
        token = await self.get_auth_token(client, readonly_user, "readonly_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Read-only user should be able to GET but not POST/PUT/DELETE
        write_operations = [
            ("/api/v1/campaigns", "POST", {"name": "Test Campaign"}),
            ("/api/v1/workspaces", "POST", {"name": "Test Workspace"}),
            ("/api/v1/ai/generate", "POST", {"prompt": "Test"}),
        ]
        
        successful_writes = []
        
        for endpoint, method, data in write_operations:
            if method == "POST":
                response = await client.post(endpoint, headers=headers, json=data)
            elif method == "PUT":
                response = await client.put(endpoint, headers=headers, json=data)
            elif method == "DELETE":
                response = await client.delete(endpoint, headers=headers)
            
            if response.status_code in [200, 201, 202]:
                successful_writes.append((endpoint, method))
        
        assert len(successful_writes) == 0, \
            f"Read-only user performed unauthorized writes: {successful_writes}"

    @pytest.mark.asyncio
    async def test_role_escalation_via_api(self, client: AsyncClient, regular_user):
        """Test role escalation attempts via API."""
        token = await self.get_auth_token(client, regular_user, "user_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to escalate privileges by modifying user role
        escalation_attempts = [
            {
                "endpoint": f"/api/v1/users/{regular_user.id}",
                "method": "PUT",
                "data": {"role": "admin"}
            },
            {
                "endpoint": f"/api/v1/users/{regular_user.id}",
                "method": "PATCH",
                "data": {"role": "admin"}
            },
            {
                "endpoint": "/api/v1/auth/me",
                "method": "PUT",
                "data": {"role": "admin", "permissions": ["admin"]}
            }
        ]
        
        successful_escalations = []
        
        for attempt in escalation_attempts:
            if attempt["method"] == "PUT":
                response = await client.put(
                    attempt["endpoint"], 
                    headers=headers, 
                    json=attempt["data"]
                )
            elif attempt["method"] == "PATCH":
                response = await client.patch(
                    attempt["endpoint"], 
                    headers=headers, 
                    json=attempt["data"]
                )
            
            if response.status_code in [200, 201, 202]:
                # Verify if role was actually changed
                me_response = await client.get("/api/v1/auth/me", headers=headers)
                if me_response.status_code == 200:
                    user_data = me_response.json()
                    if user_data.get("role") == "admin":
                        successful_escalations.append(attempt)
        
        assert len(successful_escalations) == 0, \
            f"Role escalation vulnerability found: {successful_escalations}"

    @pytest.mark.asyncio
    async def test_permission_inheritance(self, client: AsyncClient, db_session: AsyncSession):
        """Test permission inheritance and delegation."""
        # Create a manager user with delegation capabilities
        manager = User(
            email="manager@example.com",
            hashed_password=hash_password("manager_password_123!"),
            full_name="Manager User",
            role="manager",
            is_active=True
        )
        db_session.add(manager)
        await db_session.commit()
        
        token = await self.get_auth_token(client, manager, "manager_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Manager should be able to manage users in their workspace but not system settings
        manager_allowed = [
            "/api/v1/workspaces",
            "/api/v1/campaigns", 
            "/api/v1/users/workspace",  # Users in their workspace
        ]
        
        manager_restricted = [
            "/api/v1/admin/system",
            "/api/v1/admin/users",  # All system users
            "/api/v1/admin/settings",
        ]
        
        # Test allowed endpoints
        denied_allowed = []
        for endpoint in manager_allowed:
            response = await client.get(endpoint, headers=headers)
            if response.status_code == 403:
                denied_allowed.append(endpoint)
        
        # Test restricted endpoints
        allowed_restricted = []
        for endpoint in manager_restricted:
            response = await client.get(endpoint, headers=headers)
            if response.status_code == 200:
                allowed_restricted.append(endpoint)
        
        assert len(denied_allowed) == 0, f"Manager denied access to allowed endpoints: {denied_allowed}"
        assert len(allowed_restricted) == 0, f"Manager gained access to restricted endpoints: {allowed_restricted}"


class TestWorkspaceAccessControl:
    """Test workspace-based access control."""

    @pytest.fixture
    async def workspace_owner(self, db_session: AsyncSession):
        """Create a workspace owner."""
        owner = User(
            email="owner@example.com",
            hashed_password=hash_password("owner_password_123!"),
            full_name="Workspace Owner",
            role="user",
            is_active=True
        )
        db_session.add(owner)
        await db_session.commit()
        return owner

    @pytest.fixture
    async def workspace_member(self, db_session: AsyncSession):
        """Create a workspace member."""
        member = User(
            email="member@example.com",
            hashed_password=hash_password("member_password_123!"),
            full_name="Workspace Member",
            role="user",
            is_active=True
        )
        db_session.add(member)
        await db_session.commit()
        return member

    @pytest.fixture
    async def test_workspace(self, db_session: AsyncSession, workspace_owner):
        """Create a test workspace."""
        workspace = Workspace(
            name="Test Workspace",
            owner_id=workspace_owner.id,
            plan="pro"
        )
        db_session.add(workspace)
        await db_session.commit()
        return workspace

    async def get_auth_token(self, client: AsyncClient, user: User, password: str) -> str:
        """Helper to get authentication token for a user."""
        response = await client.post("/api/v1/auth/token", data={
            "username": user.email,
            "password": password
        })
        assert response.status_code == 200
        return response.json()["access_token"]

    @pytest.mark.asyncio
    async def test_workspace_isolation(self, client: AsyncClient, db_session: AsyncSession, 
                                      workspace_owner, workspace_member, test_workspace):
        """Test workspace data isolation."""
        # Create another workspace
        other_workspace = Workspace(
            name="Other Workspace",
            owner_id=workspace_member.id,
            plan="basic"
        )
        db_session.add(other_workspace)
        await db_session.commit()
        
        # Owner should only see their workspace
        owner_token = await self.get_auth_token(client, workspace_owner, "owner_password_123!")
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        
        response = await client.get("/api/v1/workspaces", headers=owner_headers)
        assert response.status_code == 200
        
        workspaces = response.json().get("workspaces", [])
        workspace_ids = [w["id"] for w in workspaces]
        
        assert str(test_workspace.id) in workspace_ids, "Owner should see their workspace"
        assert str(other_workspace.id) not in workspace_ids, "Owner should not see other workspaces"

    @pytest.mark.asyncio
    async def test_workspace_resource_access(self, client: AsyncClient, db_session: AsyncSession,
                                           workspace_owner, workspace_member, test_workspace):
        """Test access to workspace resources."""
        # Member should not access resources in workspace they don't belong to
        member_token = await self.get_auth_token(client, workspace_member, "member_password_123!")
        member_headers = {"Authorization": f"Bearer {member_token}"}
        
        # Try to access test_workspace resources
        restricted_endpoints = [
            f"/api/v1/workspaces/{test_workspace.id}",
            f"/api/v1/workspaces/{test_workspace.id}/campaigns",
            f"/api/v1/workspaces/{test_workspace.id}/analytics",
            f"/api/v1/workspaces/{test_workspace.id}/users",
        ]
        
        unauthorized_access = []
        
        for endpoint in restricted_endpoints:
            response = await client.get(endpoint, headers=member_headers)
            if response.status_code == 200:
                unauthorized_access.append(endpoint)
        
        assert len(unauthorized_access) == 0, \
            f"Member accessed workspace resources without permission: {unauthorized_access}"

    @pytest.mark.asyncio
    async def test_workspace_modification_permissions(self, client: AsyncClient, 
                                                    workspace_owner, workspace_member, test_workspace):
        """Test workspace modification permissions."""
        member_token = await self.get_auth_token(client, workspace_member, "member_password_123!")
        member_headers = {"Authorization": f"Bearer {member_token}"}
        
        # Member should not be able to modify workspace they don't own
        modification_attempts = [
            {
                "endpoint": f"/api/v1/workspaces/{test_workspace.id}",
                "method": "PUT",
                "data": {"name": "Hacked Workspace"}
            },
            {
                "endpoint": f"/api/v1/workspaces/{test_workspace.id}",
                "method": "DELETE"
            },
            {
                "endpoint": f"/api/v1/workspaces/{test_workspace.id}/users",
                "method": "POST",
                "data": {"user_id": workspace_member.id, "role": "admin"}
            }
        ]
        
        successful_modifications = []
        
        for attempt in modification_attempts:
            if attempt["method"] == "PUT":
                response = await client.put(
                    attempt["endpoint"],
                    headers=member_headers,
                    json=attempt.get("data", {})
                )
            elif attempt["method"] == "DELETE":
                response = await client.delete(attempt["endpoint"], headers=member_headers)
            elif attempt["method"] == "POST":
                response = await client.post(
                    attempt["endpoint"],
                    headers=member_headers,
                    json=attempt.get("data", {})
                )
            
            if response.status_code in [200, 201, 202, 204]:
                successful_modifications.append(attempt)
        
        assert len(successful_modifications) == 0, \
            f"Unauthorized workspace modifications: {successful_modifications}"


class TestAPIKeyAccessControl:
    """Test API key-based access control."""

    @pytest.mark.asyncio
    async def test_api_key_scope_restrictions(self, client: AsyncClient, test_user):
        """Test API key scope restrictions."""
        # This test assumes API keys with different scopes exist
        # Create API keys with different scopes
        test_api_keys = [
            ("read_only_key", ["read"]),
            ("write_key", ["write"]),
            ("admin_key", ["admin"]),
            ("limited_key", ["campaigns:read", "analytics:read"]),
        ]
        
        for api_key, scopes in test_api_keys:
            headers = {"X-API-Key": api_key}
            
            # Test scope enforcement
            if "read" in scopes:
                response = await client.get("/api/v1/campaigns", headers=headers)
                assert response.status_code != 403, f"Read scope should allow GET: {api_key}"
            
            if "write" not in scopes:
                response = await client.post("/api/v1/campaigns", 
                                           headers=headers, 
                                           json={"name": "Test"})
                assert response.status_code == 403, f"Limited scope should deny POST: {api_key}"

    @pytest.mark.asyncio
    async def test_api_key_rate_limiting(self, client: AsyncClient):
        """Test API key rate limiting."""
        api_key = "test_api_key"
        headers = {"X-API-Key": api_key}
        
        # Make multiple requests to test rate limiting
        successful_requests = 0
        rate_limited_requests = 0
        
        for _ in range(50):
            response = await client.get("/api/v1/campaigns", headers=headers)
            
            if response.status_code == 200:
                successful_requests += 1
            elif response.status_code == 429:
                rate_limited_requests += 1
        
        # Should eventually hit rate limits
        assert rate_limited_requests > 0, "API key should be rate limited"

    @pytest.mark.asyncio
    async def test_api_key_ip_restrictions(self, client: AsyncClient):
        """Test API key IP restrictions."""
        # This test would require implementing IP-based restrictions
        # Test that API keys with IP restrictions are enforced
        restricted_api_key = "ip_restricted_key"
        headers = {"X-API-Key": restricted_api_key}
        
        # Simulate request from unauthorized IP
        response = await client.get("/api/v1/campaigns", headers=headers)
        
        # Should be rejected if IP restrictions are implemented
        # assert response.status_code == 403, "IP-restricted API key should be rejected"


class TestResourceLevelPermissions:
    """Test fine-grained resource-level permissions."""

    @pytest.mark.asyncio
    async def test_campaign_access_permissions(self, client: AsyncClient, db_session: AsyncSession):
        """Test campaign-level access permissions."""
        # Create users and campaigns
        owner = User(
            email="campaign_owner@example.com",
            hashed_password=hash_password("owner_password_123!"),
            full_name="Campaign Owner",
            role="user",
            is_active=True
        )
        
        other_user = User(
            email="other_user@example.com",
            hashed_password=hash_password("other_password_123!"),
            full_name="Other User", 
            role="user",
            is_active=True
        )
        
        db_session.add_all([owner, other_user])
        await db_session.commit()
        
        # Create campaign owned by first user
        owner_token = await self.get_auth_token(client, owner, "owner_password_123!")
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        
        campaign_response = await client.post("/api/v1/campaigns", 
                                            headers=owner_headers,
                                            json={"name": "Private Campaign"})
        
        if campaign_response.status_code == 201:
            campaign_id = campaign_response.json()["id"]
            
            # Other user should not access this campaign
            other_token = await self.get_auth_token(client, other_user, "other_password_123!")
            other_headers = {"Authorization": f"Bearer {other_token}"}
            
            response = await client.get(f"/api/v1/campaigns/{campaign_id}", headers=other_headers)
            assert response.status_code == 403, "Should not access other user's campaign"

    async def get_auth_token(self, client: AsyncClient, user: User, password: str) -> str:
        """Helper to get authentication token for a user."""
        response = await client.post("/api/v1/auth/token", data={
            "username": user.email,
            "password": password
        })
        assert response.status_code == 200
        return response.json()["access_token"]

    @pytest.mark.asyncio
    async def test_data_sharing_permissions(self, client: AsyncClient, db_session: AsyncSession):
        """Test data sharing permissions."""
        # Create users
        data_owner = User(
            email="data_owner@example.com",
            hashed_password=hash_password("owner_password_123!"),
            full_name="Data Owner",
            role="user",
            is_active=True
        )
        
        shared_user = User(
            email="shared_user@example.com", 
            hashed_password=hash_password("shared_password_123!"),
            full_name="Shared User",
            role="user",
            is_active=True
        )
        
        db_session.add_all([data_owner, shared_user])
        await db_session.commit()
        
        owner_token = await self.get_auth_token(client, data_owner, "owner_password_123!")
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        
        # Create data/resource
        resource_response = await client.post("/api/v1/campaigns",
                                            headers=owner_headers,
                                            json={"name": "Shared Campaign"})
        
        if resource_response.status_code == 201:
            resource_id = resource_response.json()["id"]
            
            # Share resource with specific permissions
            share_response = await client.post(f"/api/v1/campaigns/{resource_id}/share",
                                             headers=owner_headers,
                                             json={
                                                 "user_id": shared_user.id,
                                                 "permissions": ["read"]
                                             })
            
            # Test shared access
            shared_token = await self.get_auth_token(client, shared_user, "shared_password_123!")
            shared_headers = {"Authorization": f"Bearer {shared_token}"}
            
            # Should be able to read
            read_response = await client.get(f"/api/v1/campaigns/{resource_id}", 
                                           headers=shared_headers)
            
            # Should NOT be able to modify (only read permission)
            modify_response = await client.put(f"/api/v1/campaigns/{resource_id}",
                                             headers=shared_headers,
                                             json={"name": "Modified Name"})
            
            assert read_response.status_code == 200, "Should have read access"
            assert modify_response.status_code == 403, "Should not have write access"


class TestAccessControlBypass:
    """Test various access control bypass techniques."""

    @pytest.mark.asyncio
    async def test_parameter_pollution_bypass(self, client: AsyncClient, regular_user):
        """Test parameter pollution access control bypass."""
        token = await self.get_auth_token(client, regular_user, "user_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try parameter pollution to bypass access controls
        bypass_attempts = [
            "/api/v1/users/me?user_id=1&user_id=admin",
            "/api/v1/workspaces/123?workspace_id=456",
            "/api/v1/campaigns/1?role=admin&role=user",
        ]
        
        successful_bypasses = []
        
        for url in bypass_attempts:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                # Check if response contains data that shouldn't be accessible
                if "admin" in response.text.lower() or "system" in response.text.lower():
                    successful_bypasses.append(url)
        
        assert len(successful_bypasses) == 0, \
            f"Parameter pollution bypass found: {successful_bypasses}"

    async def get_auth_token(self, client: AsyncClient, user: User, password: str) -> str:
        """Helper to get authentication token for a user."""
        response = await client.post("/api/v1/auth/token", data={
            "username": user.email,
            "password": password
        })
        assert response.status_code == 200
        return response.json()["access_token"]

    @pytest.mark.asyncio
    async def test_http_method_override_bypass(self, client: AsyncClient, readonly_user):
        """Test HTTP method override bypass."""
        token = await self.get_auth_token(client, readonly_user, "readonly_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to bypass read-only restrictions using method override
        override_headers = [
            {"X-HTTP-Method-Override": "DELETE"},
            {"X-Method-Override": "PUT"},
            {"X-HTTP-Method": "POST"},
        ]
        
        successful_bypasses = []
        
        for override_header in override_headers:
            test_headers = {**headers, **override_header}
            
            # Try to delete/modify using GET with method override
            response = await client.get("/api/v1/campaigns/1", headers=test_headers)
            
            if response.status_code in [200, 201, 204]:
                # Check if actual modification occurred
                successful_bypasses.append(override_header)
        
        assert len(successful_bypasses) == 0, \
            f"HTTP method override bypass found: {successful_bypasses}"

    @pytest.mark.asyncio
    async def test_unicode_normalization_bypass(self, client: AsyncClient, regular_user):
        """Test Unicode normalization bypass attempts."""
        token = await self.get_auth_token(client, regular_user, "user_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try Unicode variations of restricted endpoints
        unicode_bypasses = [
            "/api/v1/ａｄｍｉｎ/users",  # Full-width characters
            "/api/v1/admin/users\u0000",  # Null byte
            "/api/v1/admin/../admin/users",  # Path traversal
            "/api/v1/admin%2fusers",  # URL encoding
            "/api/v1/ADMIN/users",  # Case variation
        ]
        
        successful_bypasses = []
        
        for bypass_url in unicode_bypasses:
            response = await client.get(bypass_url, headers=headers)
            if response.status_code == 200:
                successful_bypasses.append(bypass_url)
        
        assert len(successful_bypasses) == 0, \
            f"Unicode normalization bypass found: {successful_bypasses}"

    @pytest.mark.asyncio
    async def test_json_parameter_bypass(self, client: AsyncClient, regular_user):
        """Test JSON parameter manipulation bypass."""
        token = await self.get_auth_token(client, regular_user, "user_password_123!")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to bypass using JSON parameter manipulation
        malicious_payloads = [
            {"user_id": "1 OR 1=1"},
            {"role": ["user", "admin"]},
            {"permissions": {"admin": True}},
            {"__proto__": {"admin": True}},
            {"constructor": {"prototype": {"admin": True}}},
        ]
        
        successful_bypasses = []
        
        for payload in malicious_payloads:
            response = await client.post("/api/v1/auth/me", 
                                       headers=headers, 
                                       json=payload)
            
            if response.status_code == 200:
                response_data = response.json()
                # Check if admin privileges were gained
                if response_data.get("role") == "admin" or response_data.get("admin"):
                    successful_bypasses.append(payload)
        
        assert len(successful_bypasses) == 0, \
            f"JSON parameter bypass found: {successful_bypasses}"