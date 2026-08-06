"""
Development Data Seed Script
=============================
Phase 3.3 Production Hardening: replaces TEST_ACCOUNTS hardcoded in auth/api.py

Usage:
    python scripts/seed_dev_data.py

Environment:
    Only run in development or staging. NEVER in production.
    Requires DATABASE_URL or uses sqlite:///platform.db by default.

This script creates the standard dev/test IAM identities through the proper
database path (not hardcoded in application code).
"""
import os
import sys
import uuid
import hashlib
import logging

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Safety guard — refuse to run in production
_env = os.getenv("APP_ENV", "development").lower()
if _env == "production":
    print("ERROR: seed_dev_data.py must not be run in a production environment.")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def _sha256_hash(password: str) -> str:
    """SHA-256 hash for legacy compatibility. bcrypt migration handled on first login."""
    h = hashlib.sha256()
    h.update(password.encode("utf-8"))
    return h.hexdigest()


DEV_ACCOUNTS = [
    {
        "email": "admin@myschool.local",
        "username": "admin",
        "password": "Admin@123",
        "role": "super_admin",
        "first_name": "Platform",
        "last_name": "Admin",
        "tenant_id": "dev_tenant",
    },
    {
        "email": "principal@myschool.local",
        "username": "principal",
        "password": "Principal@123",
        "role": "admin",
        "first_name": "School",
        "last_name": "Principal",
        "tenant_id": "dev_tenant",
    },
    {
        "email": "teacher@myschool.local",
        "username": "teacher",
        "password": "Teacher@123",
        "role": "teacher",
        "first_name": "John",
        "last_name": "Teacher",
        "tenant_id": "dev_tenant",
    },
    {
        "email": "student@myschool.local",
        "username": "student",
        "password": "Student@123",
        "role": "student",
        "first_name": "Jane",
        "last_name": "Student",
        "tenant_id": "dev_tenant",
    },
    {
        "email": "parent@myschool.local",
        "username": "parent",
        "password": "Parent@123",
        "role": "parent",
        "first_name": "Bob",
        "last_name": "Parent",
        "tenant_id": "dev_tenant",
    },
]


def seed(db_url: str | None = None):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    db_url = db_url or os.getenv("DATABASE_URL", "sqlite:///platform.db")
    engine = create_engine(db_url, connect_args={"check_same_thread": False} if "sqlite" in db_url else {})
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        from src.domain.auth.infrastructure.models import (
            UserIdentityDB, UserCredentialsDB, AuthRoleDB, AuthUserRoleDB
        )

        for acct in DEV_ACCOUNTS:
            # Check if identity already exists
            existing = session.query(UserIdentityDB).filter_by(
                primary_email=acct["email"]
            ).first()
            if existing:
                logger.info(f"Identity {acct['email']} already exists — skipping.")
                continue

            identity_id = str(uuid.uuid4())
            identity = UserIdentityDB(
                id=identity_id,
                tenant_id=acct["tenant_id"],
                primary_email=acct["email"],
                username=acct["username"],
                first_name=acct["first_name"],
                last_name=acct["last_name"],
                is_active=True,
                email_verified=True,
            )
            session.add(identity)

            credentials = UserCredentialsDB(
                id=str(uuid.uuid4()),
                identity_id=identity_id,
                # SHA-256 for initial seed; will be upgraded to bcrypt on first login
                password_hash=_sha256_hash(acct["password"]),
                password_hash_algorithm="sha256",
                failed_login_attempts=0,
            )
            session.add(credentials)

            # Find or create role
            role = session.query(AuthRoleDB).filter_by(name=acct["role"]).first()
            if role:
                user_role = AuthUserRoleDB(
                    identity_id=identity_id,
                    role_id=role.id,
                )
                session.add(user_role)

            logger.info(f"Created dev account: {acct['email']} (role: {acct['role']})")

        session.commit()
        logger.info("Dev data seed complete.")

    except Exception as e:
        session.rollback()
        logger.error(f"Seed failed: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
    print("\nDev accounts seeded. Use scripts/seed_dev_data.py to recreate if needed.")
    print("These credentials are for development only. Do NOT use in production.")
