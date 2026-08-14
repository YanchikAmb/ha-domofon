"""Last user + access log."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import DomofonEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(
        [DomofonLastUser(hass, entry), DomofonAccessLog(hass, entry)]
    )


class _Base(DomofonEntity, SensorEntity):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    def _store(self) -> dict:
        return self.hass.data[DOMAIN][self._entry.entry_id]

    @callback
    def refresh(self) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.hass.bus.async_listen("domofon_access", lambda _e: self.refresh())
        )


class DomofonLastUser(_Base):
    _attr_name = "Domofon last user"
    _attr_unique_id = "domofon_last_user"
    _attr_icon = "mdi:account"

    @property
    def native_value(self) -> str | None:
        return self._store().get("last_who")

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "method": self._store().get("last_method"),
            "user_id": self._store().get("last_user_id"),
            "time": self._store().get("last_time"),
        }


class DomofonAccessLog(_Base):
    _attr_name = "Domofon access log"
    _attr_unique_id = "domofon_access_log"
    _attr_icon = "mdi:account-clock"

    @property
    def native_value(self) -> str | None:
        return self._store().get("last_line") or "—"

    @property
    def extra_state_attributes(self) -> dict:
        return {"entries": self._store().get("entries") or []}
