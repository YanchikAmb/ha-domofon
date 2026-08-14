"""Shared device grouping."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN


class DomofonEntity:
    """Attach entities to one Домофон device."""

    _entry: ConfigEntry

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name="Домофон",
            manufacturer="Dahua",
            model="ASI",
        )
