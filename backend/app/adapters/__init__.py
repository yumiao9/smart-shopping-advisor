"""Platform adapters package."""

from app.adapters.base import PlatformAdapter
from app.adapters.router import AdapterRouter

# Lazy imports to avoid requiring optional deps at startup
__all__ = ["PlatformAdapter", "AdapterRouter"]
