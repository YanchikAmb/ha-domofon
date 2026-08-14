"""Poll ASI door magnet."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .cgi import get_door_open
from .const import CONF_PANEL_HOST, CONF_PANEL_PASSWORD, CONF_PANEL_USER, DOMAIN

_LOGGER = logging.getLogger(__name__)


class DomofonCoordinator(DataUpdateCoordinator[bool | None]):
    def __init__(self, hass: HomeAssistant, data: dict) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=10),
        )
        self._data = data

    async def _async_update_data(self) -> bool | None:
        return await get_door_open(
            self._data[CONF_PANEL_HOST],
            self._data[CONF_PANEL_USER],
            self._data[CONF_PANEL_PASSWORD],
        )
