import os
import requests
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("setup_keycloak")

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://localhost:8081")
ADMIN_USER = os.getenv("KEYCLOAK_ADMIN", "admin")
ADMIN_PASS = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin")
REALM_NAME = "my-school-os"

def wait_for_keycloak():
    for _ in range(30):
        try:
            r = requests.get(f"{KEYCLOAK_URL}/")
            if r.status_code == 200:
                logger.info("Keycloak is ready.")
                return
        except requests.exceptions.ConnectionError:
            pass
        logger.info("Waiting for Keycloak to start...")
        time.sleep(2)
    raise Exception("Keycloak did not start in time")

def get_admin_token():
    url = f"{KEYCLOAK_URL}/realms/master/protocol/openid-connect/token"
    data = {
        "client_id": "admin-cli",
        "username": ADMIN_USER,
        "password": ADMIN_PASS,
        "grant_type": "password"
    }
    r = requests.post(url, data=data)
    r.raise_for_status()
    return r.json()["access_token"]

def setup_realm(token):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    # Create realm
    realm_payload = {
        "realm": REALM_NAME,
        "enabled": True,
        "registrationAllowed": True,
        "resetPasswordAllowed": True,
        "roles": {
            "realm": [
                {"name": "admin"},
                {"name": "admissions_officer"},
                {"name": "student"},
                {"name": "instructor"},
                {"name": "marketing"},
                {"name": "applicant"}
            ]
        }
    }
    
    r = requests.post(f"{KEYCLOAK_URL}/admin/realms", json=realm_payload, headers=headers)
    if r.status_code == 201:
        logger.info(f"Realm {REALM_NAME} created.")
    elif r.status_code == 409:
        logger.info(f"Realm {REALM_NAME} already exists.")
    else:
        logger.error(f"Failed to create realm: {r.text}")
        r.raise_for_status()

    # Create users
    users = [
        {"username": "admin_user", "password": "password", "roles": ["admin"]},
        {"username": "admissions_user", "password": "password", "roles": ["admissions_officer"]},
        {"username": "student_user", "password": "password", "roles": ["student"]},
        {"username": "instructor_user", "password": "password", "roles": ["instructor"]},
        {"username": "marketing_user", "password": "password", "roles": ["marketing"]},
        {"username": "applicant_user", "password": "password", "roles": ["applicant"]}
    ]
    
    for user in users:
        # Create user
        user_payload = {
            "username": user["username"],
            "enabled": True,
            "credentials": [{"type": "password", "value": user["password"], "temporary": False}]
        }
        r = requests.post(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/users", json=user_payload, headers=headers)
        if r.status_code == 201:
            logger.info(f"User {user['username']} created.")
        elif r.status_code == 409:
            logger.info(f"User {user['username']} already exists.")
            continue
        else:
            logger.error(f"Failed to create user {user['username']}: {r.text}")
            continue
            
        # Get user id
        r = requests.get(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/users?username={user['username']}", headers=headers)
        user_id = r.json()[0]["id"]
        
        # Add roles to user
        role_payload = []
        for role_name in user["roles"]:
            r = requests.get(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/roles/{role_name}", headers=headers)
            if r.status_code == 200:
                role_payload.append(r.json())
        
        if role_payload:
            r = requests.post(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/users/{user_id}/role-mappings/realm", json=role_payload, headers=headers)
            if r.status_code == 204:
                logger.info(f"Roles {user['roles']} assigned to user {user['username']}.")
            else:
                logger.error(f"Failed to assign roles to user {user['username']}: {r.text}")

    # Create custom client for the application
    client_payload = {
        "clientId": "my-school-os-app",
        "publicClient": True,
        "directAccessGrantsEnabled": True,
        "fullScopeAllowed": True
    }
    r = requests.post(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/clients", json=client_payload, headers=headers)
    if r.status_code == 201:
        logger.info("Custom client 'my-school-os-app' created.")
    elif r.status_code == 409:
        logger.info("Custom client 'my-school-os-app' already exists.")
    else:
        logger.error(f"Failed to create client: {r.text}")

    # Configure admin-cli to include roles in token
    r = requests.get(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/clients?clientId=admin-cli", headers=headers)
    if r.status_code == 200 and r.json():
        client_id = r.json()[0]["id"]
        r = requests.get(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/client-scopes", headers=headers)
        if r.status_code == 200:
            scopes = r.json()
            roles_scope_id = next((s["id"] for s in scopes if s["name"] == "roles"), None)
            if roles_scope_id:
                r = requests.put(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/clients/{client_id}/default-client-scopes/{roles_scope_id}", headers=headers)
                logger.info("Added 'roles' default scope to admin-cli client.")

if __name__ == "__main__":
    wait_for_keycloak()
    token = get_admin_token()
    setup_realm(token)
    logger.info("Keycloak setup complete.")
