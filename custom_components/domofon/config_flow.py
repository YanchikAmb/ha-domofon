"""Config flow: panel + passwords + entities."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback

from .cgi import get_door_open
from .const import (
    CONF_ACCESS_MAP,
    CONF_AMI_PASSWORD,
    CONF_CAMERA,
    CONF_HA_HOST,
    CONF_MEDIA_PC,
    CONF_NOTIFY,
    CONF_PANEL_HOST,
    CONF_PANEL_PASSWORD,
    CONF_PANEL_SIP_PASSWORD,
    CONF_PANEL_USER,
    CONF_PC_USER,
    CONF_PUBLIC_HOST,
    CONF_SIP_PASSWORD,
    CONF_SITE_NAME,
    CONF_TABLET_USER,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _default_ha_host(hass: HomeAssistant) -> str:
    url = str(hass.config.internal_url or "")
    host = url.replace("http://", "").replace("https://", "").split(":")[0].split("/")[0]
    return host or "192.168.0.10"


def _default_public(hass: HomeAssistant) -> str:
    url = str(hass.config.external_url or hass.config.internal_url or "")
    return url.replace("http://", "").replace("https://", "").split("/")[0]


def _sip_schema(hass: HomeAssistant) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HA_HOST, default=_default_ha_host(hass)): str,
            vol.Required(CONF_PUBLIC_HOST, default=_default_public(hass)): str,
            vol.Required(CONF_SIP_PASSWORD): str,
            vol.Required(CONF_PANEL_SIP_PASSWORD): str,
            vol.Required(CONF_AMI_PASSWORD): str,
        }
    )


def _devices_schema() -> vol.Schema:
    # Только строки: селекторы entity/user на этом шаге давали 500 и
    # HA показывал «Unknown error occurred» ещё на экране SIP.
    return vol.Schema(
        {
            vol.Optional(CONF_CAMERA): str,
            vol.Optional(CONF_NOTIFY): str,
            vol.Optional(CONF_MEDIA_PC): str,
            vol.Optional(CONF_PC_USER): str,
            vol.Optional(CONF_TABLET_USER): str,
            vol.Optional(CONF_ACCESS_MAP, default="99:Антон, 101:HA / удалённо"): str,
        }
    )


class DomofonConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def _err(self, err: BaseException) -> dict[str, str]:
        _LOGGER.exception("config flow failed")
        return {"base": "step_failed"}

    def _placeholders(self, err: BaseException) -> dict[str, str]:
        return {"error": f"{type(err).__name__}: {err}"}

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        errors: dict[str, str] = {}
        placeholders: dict[str, str] | None = None
        if user_input is not None:
            try:
                opened = await get_door_open(
                    user_input[CONF_PANEL_HOST],
                    user_input[CONF_PANEL_USER],
                    user_input[CONF_PANEL_PASSWORD],
                )
            except Exception as err:
                errors = self._err(err)
                placeholders = self._placeholders(err)
            else:
                if opened is None:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(user_input[CONF_PANEL_HOST])
                    self._abort_if_unique_id_configured()
                    self._data.update(user_input)
                    return await self.async_step_sip()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SITE_NAME, default="Дом"): str,
                    vol.Required(CONF_PANEL_HOST): str,
                    vol.Required(CONF_PANEL_USER, default="admin"): str,
                    vol.Required(CONF_PANEL_PASSWORD): str,
                }
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_sip(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            try:
                return await self.async_step_devices()
            except Exception as err:
                return self.async_show_form(
                    step_id="sip",
                    data_schema=_sip_schema(self.hass),
                    errors=self._err(err),
                    description_placeholders=self._placeholders(err),
                )
        return self.async_show_form(step_id="sip", data_schema=_sip_schema(self.hass))

    async def async_step_devices(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(
                title=self._data[CONF_SITE_NAME], data=self._data
            )
        return self.async_show_form(step_id="devices", data_schema=_devices_schema())

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return DomofonOptionsFlow()


class DomofonOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        entry = self.config_entry
        if user_input is not None:
            data = {**entry.data, **user_input}
            self.hass.config_entries.async_update_entry(entry, data=data)
            return self.async_create_entry(title="", data={})
        d = entry.data
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PANEL_HOST, default=d.get(CONF_PANEL_HOST)): str,
                    vol.Required(CONF_PANEL_USER, default=d.get(CONF_PANEL_USER)): str,
                    vol.Required(CONF_PANEL_PASSWORD, default=d.get(CONF_PANEL_PASSWORD)): str,
                    vol.Optional(
                        CONF_ACCESS_MAP,
                        default=d.get(CONF_ACCESS_MAP, ""),
                    ): str,
                }
            ),
        )
