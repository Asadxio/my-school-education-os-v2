import os
import requests
import logging

logger = logging.getLogger(__name__)

class VaultClient:
    def __init__(self):
        self.vault_addr = os.getenv("VAULT_ADDR", "http://127.0.0.1:8200")
        self.vault_token = os.getenv("VAULT_TOKEN", "")

    def get_secret(self, path: str, key: str) -> str:
        if not self.vault_token:
            if os.getenv("ENVIRONMENT", "development") == "production":
                raise RuntimeError("Production Vault token must be configured. Cannot fallback to local/insecure secrets.")
            # Fallback for local development if Vault is not configured
            val = os.getenv(f"{path.upper().replace('/', '_')}_{key.upper()}")
            if val:
                return val
            return f"local-{key}-secret"
            
        try:
            url = f"{self.vault_addr}/v1/secret/data/{path}"
            headers = {"X-Vault-Token": self.vault_token}
            response = requests.get(url, headers=headers, timeout=5.0)
            response.raise_for_status()
            data = response.json()
            return data["data"]["data"].get(key, "")
        except Exception as e:
            logger.error(f"Failed to fetch secret from vault: {str(e)}")
            raise
