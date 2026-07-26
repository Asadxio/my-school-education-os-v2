"""
Backward-compatibility shim.
All new code should import from src.shared.config.base or src.shared.config.
This module re-exports PlatformConfig and config to avoid breaking existing imports.
"""
from src.shared.config.base import AppSettings, get_settings

# Alias for backward compatibility
PlatformConfig = AppSettings
config = get_settings()

__all__ = ["PlatformConfig", "config", "AppSettings", "get_settings"]
