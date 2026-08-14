"""Door + call binary sensors."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import DomofonCoordinator
from .entity import DomofonEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coord: DomofonCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [DomofonDoorSensor(coord, entry), DomofonCallSensor(hass, entry)]
    )


class DomofonDoorSensor(DomofonEntity, CoordinatorEntity[DomofonCoordinator], BinarySensorEntity):
    _attr_name = "Domofon door"
    _attr_device_class = BinarySensorDeviceClass.DOOR
    _attr_unique_id = "domofon_door"

    def __init__(self, coordinator: DomofonCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data


class DomofonCallSensor(DomofonEntity, BinarySensorEntity):
    _attr_name = "Domofon call"
    _attr_icon = "mdi:doorbell-video"
    _attr_unique_id = "domofon_call"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    @property
    def is_on(self) -> bool:
        return bool(self.hass.data[DOMAIN][self._entry.entry_id].get("call_active"))

    @callback
    def refresh(self) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.hass.bus.async_listen("domofon_call_update", lambda _e: self.refresh())
        )
