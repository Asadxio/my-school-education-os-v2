import os
import logging
import httpx
import asyncio
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "my-school-os")
KEYCLOAK_ADMIN_USER = os.getenv("KEYCLOAK_ADMIN_USER", "admin")
KEYCLOAK_ADMIN_PASSWORD = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin")
KEYCLOAK_ADMIN_CLIENT_ID = os.getenv("KEYCLOAK_ADMIN_CLIENT_ID", "admin-cli")

class KeycloakAdminClient:
    def __init__(self, base_url: str = KEYCLOAK_URL):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=10.0)

    async def close(self):
        await self._client.aclose()

    async def _request_with_retry(self, method: str, url: str, retries: int = 3, **kwargs) -> httpx.Response:
        """Helper to make async HTTP requests with retries and exponential backoff."""
        backoff = 0.5
        for attempt in range(retries):
            try:
                response = await self._client.request(method, url, **kwargs)
                return response
            except (httpx.ConnectError, httpx.TimeoutException) as e:
                if attempt == retries - 1:
                    logger.error(f"Keycloak request failed after {retries} attempts: {e}")
                    raise
                logger.warning(f"Keycloak connection failed (attempt {attempt + 1}/{retries}). Retrying in {backoff}s...")
                await asyncio.sleep(backoff)
                backoff *= 2

    async def get_admin_token(self) -> str:
        """Authenticate with Keycloak as master admin and return access token."""
        url = f"{self.base_url}/realms/master/protocol/openid-connect/token"
        data = {
            "client_id": KEYCLOAK_ADMIN_CLIENT_ID,
            "username": KEYCLOAK_ADMIN_USER,
            "password": KEYCLOAK_ADMIN_PASSWORD,
            "grant_type": "password"
        }
        resp = await self._request_with_retry("POST", url, data=data)
        if resp.status_code != 200:
            logger.error(f"Failed to fetch Keycloak admin token: {resp.status_code} - {resp.text}")
            raise Exception(f"Failed to authenticate with Keycloak master admin: {resp.text}")
        return resp.json()["access_token"]

    async def create_user(self, email: str, name: str, phone: str, password: str, tenant_id: str) -> str:
        """
        Create a new user in the realm.
        Returns the Keycloak user ID.
        """
        token = await self.get_admin_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # Split full name into first and last name
        name_parts = name.strip().split(" ", 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        user_payload = {
            "username": email,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": True,
            "emailVerified": True,
            "attributes": {
                "tenant_id": [tenant_id],
                "phone": [phone]
            },
            "credentials": [
                {
                    "type": "password",
                    "value": password,
                    "temporary": False
                }
            ]
        }
        
        url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/users"
        resp = await self._request_with_retry("POST", url, json=user_payload, headers=headers)
        
        if resp.status_code == 201:
            # User created. Fetch the created user ID.
            search_url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/users?username={email}"
            search_resp = await self._request_with_retry("GET", search_url, headers=headers)
            if search_resp.status_code == 200 and len(search_resp.json()) > 0:
                user_id = search_resp.json()[0]["id"]
                logger.info(f"Successfully created Keycloak user {email} with ID {user_id}")
                return user_id
            raise Exception("Keycloak user created but search did not return user ID")
        elif resp.status_code == 409:
            # User already exists. Get their ID to enable idempotency.
            search_url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/users?username={email}"
            search_resp = await self._request_with_retry("GET", search_url, headers=headers)
            if search_resp.status_code == 200 and len(search_resp.json()) > 0:
                user_id = search_resp.json()[0]["id"]
                logger.warning(f"Keycloak user {email} already exists with ID {user_id}")
                return user_id
            raise Exception("Keycloak user already exists conflict (409) but search did not return details")
        else:
            logger.error(f"Failed to create Keycloak user {email}: {resp.status_code} - {resp.text}")
            raise Exception(f"Failed to create Keycloak user: {resp.text}")

    async def assign_role(self, user_id: str, role_name: str):
        """Map a realm-level role to a user."""
        token = await self.get_admin_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # 1. Fetch role definition to get its ID
        role_url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/roles/{role_name}"
        role_resp = await self._request_with_retry("GET", role_url, headers=headers)
        if role_resp.status_code != 200:
            # Attempt to create the role first if it doesn't exist
            logger.info(f"Role {role_name} not found. Attempting to create it...")
            create_role_url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/roles"
            await self._request_with_retry("POST", create_role_url, json={"name": role_name}, headers=headers)
            role_resp = await self._request_with_retry("GET", role_url, headers=headers)
            if role_resp.status_code != 200:
                raise Exception(f"Role {role_name} does not exist in realm {KEYCLOAK_REALM} and could not be created")
        
        role_data = role_resp.json()
        
        # 2. Assign role to user
        map_url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/users/{user_id}/role-mappings/realm"
        map_resp = await self._request_with_retry("POST", map_url, json=[{
            "id": role_data["id"],
            "name": role_data["name"]
        }], headers=headers)
        
        if map_resp.status_code not in [200, 204]:
            logger.error(f"Failed to map Keycloak role {role_name} to user {user_id}: {map_resp.status_code} - {map_resp.text}")
            raise Exception(f"Failed to assign role to Keycloak user: {map_resp.text}")
        logger.info(f"Mapped role {role_name} to Keycloak user {user_id}")

    async def delete_user(self, user_id: str) -> bool:
        """Delete a user from the realm (compensation logic)."""
        token = await self.get_admin_token()
        headers = {
            "Authorization": f"Bearer {token}"
        }
        url = f"{self.base_url}/admin/realms/{KEYCLOAK_REALM}/users/{user_id}"
        resp = await self._request_with_retry("DELETE", url, headers=headers)
        if resp.status_code in [200, 204]:
            logger.info(f"Compensated/Deleted Keycloak user ID {user_id}")
            return True
        elif resp.status_code == 404:
            logger.warning(f"Keycloak user ID {user_id} not found during deletion (already cleaned up)")
            return True
        else:
            logger.error(f"Failed to delete Keycloak user ID {user_id}: {resp.status_code} - {resp.text}")
            return False
