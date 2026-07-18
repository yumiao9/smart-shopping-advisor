"""URL router that dispatches to the correct platform adapter."""

import re
from app.adapters.base import PlatformAdapter


class AdapterRouter:
    """Routes a product URL to the correct platform adapter."""

    def __init__(self):
        self._adapters: list[PlatformAdapter] = []

    def register(self, adapter: PlatformAdapter) -> None:
        """Register a platform adapter."""
        self._adapters.append(adapter)

    def resolve(self, url: str) -> PlatformAdapter:
        """Find the adapter that can handle the given URL.

        Raises ValueError if no adapter matches.
        """
        for adapter in self._adapters:
            if adapter.can_handle(url):
                return adapter
        raise ValueError(f"不支持的电商平台链接: {url}\n"
                         f"目前支持的平台: {[a.platform_name for a in self._adapters]}")

    @property
    def supported_platforms(self) -> list[str]:
        return [a.platform_name for a in self._adapters]


# Global router instance
router = AdapterRouter()
