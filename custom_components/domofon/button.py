"""Unlock / hangup buttons."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import DomofonEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([DomofonUnlockButton(hass, entry), DomofonHangupButton(hass, entry)])


class DomofonUnlockButton(DomofonEntity, ButtonEntity):
    _attr_name = "Домофон: открыть дверь"
    _attr_icon = "mdi:door-open"
    _attr_unique_id = "domofon_unlock_btn"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    async def async_press(self) -> None:
        await self.hass.services.async_call(DOMAIN, "unlock", blocking=True)


class DomofonHangupButton(DomofonEntity, ButtonEntity):
    _attr_name = "Домофон: сбросить"
    _attr_icon = "mdi:phone-hangup"
    _attr_unique_id = "domofon_hangup_btn"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    async def async_press(self) -> None:
        await self.hass.services.async_call(DOMAIN, "hangup", blocking=True)
