#!/usr/bin/env python3
"""
Enterprise Infrastructure Verification Script.
Validates Docker, Docker Compose, environment config, and migration framework readiness.
Exit code 0 = all checks pass. Non-zero = failure.
"""

import os
import subprocess
import sys
from typing import List, Tuple


class InfraVerifier:
    """Runs enterprise infrastructure readiness checks."""

    def __init__(self) -> None:
        self.results: List[Tuple[str, bool, str]] = []

    def check(self, name: str, passed: bool, detail: str = "") -> None:
        self.results.append((name, passed, detail))

    def check_command_exists(self, command: str, label: str) -> bool:
        try:
            result = subprocess.run(
                [command, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            version = result.stdout.strip().split("\n")[0] if result.stdout else "unknown"
            self.check(label, result.returncode == 0, version)
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            self.check(label, False, f"{command} not found")
            return False

    def check_file_exists(self, path: str, label: str) -> bool:
        exists = os.path.isfile(path)
        self.check(label, exists, path if exists else f"MISSING: {path}")
        return exists

    def check_directory_exists(self, path: str, label: str) -> bool:
        exists = os.path.isdir(path)
        self.check(label, exists, path if exists else f"MISSING: {path}")
        return exists

    def check_env_variable(self, key: str) -> bool:
        val = os.getenv(key)
        has_value = val is not None and val.strip() != ""
        self.check(
            f"ENV: {key}",
            has_value,
            f"SET ({len(val)} chars)" if has_value else "NOT SET",
        )
        return has_value

    def run_all(self, project_root: str) -> bool:
        print("=" * 60)
        print("  MY SCHOOL EDUCATION OS — INFRASTRUCTURE VERIFICATION")
        print("=" * 60)
        print()

        # 1. CLI Tools
        print("[1/6] CLI Tool Availability")
        self.check_command_exists("docker", "Docker CLI")
        self.check_command_exists("node", "Node.js Runtime")
        self.check_command_exists("python", "Python Runtime")
        self.check_command_exists("npm", "NPM Package Manager")
        print()

        # 2. Docker Infrastructure Files
        print("[2/6] Docker Infrastructure Files")
        self.check_file_exists(
            os.path.join(project_root, "infra", "docker-compose.yml"),
            "Docker Compose (Main)",
        )
        self.check_file_exists(
            os.path.join(project_root, "infra", "docker-compose.monitoring.yml"),
            "Docker Compose (Monitoring)",
        )
        self.check_file_exists(
            os.path.join(project_root, "backend", "Dockerfile"),
            "Backend Dockerfile",
        )
        self.check_file_exists(
            os.path.join(project_root, "apps", "web", "Dockerfile"),
            "Web Dockerfile",
        )
        print()

        # 3. CI/CD Configuration
        print("[3/6] CI/CD Configuration")
        self.check_file_exists(
            os.path.join(project_root, ".github", "workflows", "ci.yml"),
            "GitHub Actions CI Workflow",
        )
        print()

        # 4. Database Migration Framework
        print("[4/6] Database Migration Framework")
        self.check_file_exists(
            os.path.join(project_root, "backend", "alembic.ini"),
            "Alembic Configuration",
        )
        self.check_file_exists(
            os.path.join(project_root, "backend", "alembic", "env.py"),
            "Alembic Environment",
        )
        self.check_directory_exists(
            os.path.join(project_root, "backend", "alembic", "versions"),
            "Alembic Versions Directory",
        )
        print()

        # 5. Scripts & Tooling
        print("[5/6] Scripts & Tooling")
        self.check_file_exists(
            os.path.join(project_root, "scripts", "validate-env.py"),
            "Environment Validator Script",
        )
        self.check_file_exists(
            os.path.join(project_root, "scripts", "backup-postgres.sh"),
            "PostgreSQL Backup Script",
        )
        self.check_file_exists(
            os.path.join(project_root, "scripts", "backup-minio.sh"),
            "MinIO Backup Script",
        )
        self.check_file_exists(
            os.path.join(project_root, "scripts", "restore-postgres.sh"),
            "PostgreSQL Restore Script",
        )
        self.check_file_exists(
            os.path.join(project_root, "Makefile"),
            "Makefile",
        )
        print()

        # 6. Environment
        print("[6/6] Environment Configuration")
        self.check_file_exists(
            os.path.join(project_root, ".env.example"),
            "Environment Template (.env.example)",
        )
        print()

        # Print Results Table
        print("=" * 60)
        print("  VERIFICATION RESULTS")
        print("=" * 60)
        all_passed = True
        for name, passed, detail in self.results:
            status = "✅ PASS" if passed else "❌ FAIL"
            if not passed:
                all_passed = False
            print(f"  {status}  {name}: {detail}")

        print()
        total = len(self.results)
        passed_count = sum(1 for _, p, _ in self.results if p)
        failed_count = total - passed_count
        print(f"  Total: {total} | Passed: {passed_count} | Failed: {failed_count}")
        print("=" * 60)

        return all_passed


if __name__ == "__main__":
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    verifier = InfraVerifier()
    success = verifier.run_all(project_root)
    sys.exit(0 if success else 1)
