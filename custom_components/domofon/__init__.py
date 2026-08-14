"""Домофон: звонок SIP + дверь + журнал проходов."""

from __future__ import annotations

from datetime import datetime
import logging
from typing import Any

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers.typing import ConfigType

from .ami import ami_hangup
from .cgi import open_door
from .const import (
    CONF_ACCESS_MAP,
    CONF_AMI_PASSWORD,
    CONF_CAMERA,
    CONF_HA_HOST,
    CONF_MEDIA_PC,
    CONF_NOTIFY,
    CONF_PANEL_HOST,
    CONF_PANEL_PASSWORD,
    CONF_PANEL_USER,
    CONF_PC_USER,
    CONF_TABLET_USER,
    DOMAIN,
    WEBHOOK_ANSWERED,
    WEBHOOK_ENDED,
    WEBHOOK_RING,
)
from .coordinator import DomofonCoordinator
from .helpers import (
    access_method,
    access_who,
    as_user_id,
    browser_id_from_media,
    notify_service,
    parse_access_map,
)
from .provision import provision_files, sip_core_options

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["binary_sensor", "sensor", "button"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = dict(entry.data)
    data[CONF_PC_USER] = as_user_id(data.get(CONF_PC_USER))
    data[CONF_TABLET_USER] = as_user_id(data.get(CONF_TABLET_USER))

    coordinator = DomofonCoordinator(hass, data)
    await coordinator.async_config_entry_first_refresh()

    store: dict[str, Any] = {
        "coordinator": coordinator,
        "data": data,
        "call_active": False,
        "entries": [],
        "names": parse_access_map(data.get(CONF_ACCESS_MAP) or ""),
    }
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = store

    notes = await hass.async_add_executor_job(
        provision_files, hass.config.path(), data
    )
    for note in notes:
        _LOGGER.warning("domofon: %s", note)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _on_ring(hass_: HomeAssistant, webhook_id: str, request) -> None:
        await _start_call(hass, entry)

    async def _on_answered(hass_: HomeAssistant, webhook_id: str, request) -> None:
        await _stop_ringtone(hass, entry)

    async def _on_ended(hass_: HomeAssistant, webhook_id: str, request) -> None:
        await _clear_call(hass, entry)

    webhook.async_register(
        hass, DOMAIN, "Domofon ring", WEBHOOK_RING, _on_ring, local_only=False
    )
    webhook.async_register(
        hass, DOMAIN, "Domofon answered", WEBHOOK_ANSWERED, _on_answered, local_only=False
    )
    webhook.async_register(
        hass, DOMAIN, "Domofon ended", WEBHOOK_ENDED, _on_ended, local_only=False
    )

    @callback
    def _dahua(event) -> None:
        payload = event.data or {}
        code = payload.get("Code")
        inner = payload.get("Data") or {}
        if code == "DoorStatus":
            opened = inner.get("Status") == "Open"
            coordinator.async_set_updated_data(opened)
            return
        if code != "AccessControl":
            return
        hass.async_create_task(_record_access(hass, entry, inner))

    entry.async_on_unload(hass.bus.async_listen("dahua_event_received", _dahua))

    @callback
    def _notify_action(event) -> None:
        action = (event.data or {}).get("action")
        if action == "DOMOFON_UNLOCK":
            hass.async_create_task(hass.services.async_call(DOMAIN, "unlock", blocking=False))
        elif action == "DOMOFON_DISMISS":
            hass.async_create_task(hass.services.async_call(DOMAIN, "hangup", blocking=False))

    entry.async_on_unload(
        hass.bus.async_listen("mobile_app_notification_action", _notify_action)
    )

    async def _unlock(call: ServiceCall) -> None:
        ok = await open_door(
            data[CONF_PANEL_HOST], data[CONF_PANEL_USER], data[CONF_PANEL_PASSWORD]
        )
        if not ok:
            _LOGGER.error("domofon unlock failed")
        if call.service != "unlock_keep_call":
            await _hangup(call)

    async def _hangup(call: ServiceCall) -> None:
        await _clear_call(hass, entry)
        hosts = [data.get(CONF_HA_HOST) or "127.0.0.1", "127.0.0.1", "172.30.32.1"]
        try:
            await ami_hangup(hosts, data[CONF_AMI_PASSWORD])
        except Exception as exc:
            _LOGGER.warning("AMI hangup: %s", exc)

    async def _simulate(call: ServiceCall) -> None:
        await _start_call(hass, entry)

    hass.services.async_register(DOMAIN, "unlock", _unlock)
    hass.services.async_register(DOMAIN, "unlock_keep_call", _unlock)
    hass.services.async_register(DOMAIN, "hangup", _hangup)
    hass.services.async_register(DOMAIN, "simulate_call", _simulate)

    async def _patch_sip(_event=None) -> None:
        opts = sip_core_options(data)
        for sip in hass.config_entries.async_entries("sip_core"):
            hass.config_entries.async_update_entry(sip, options=opts)
            await hass.config_entries.async_reload(sip.entry_id)
            break

    hass.async_create_task(_patch_sip())

    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    webhook.async_unregister(hass, WEBHOOK_RING)
    webhook.async_unregister(hass, WEBHOOK_ANSWERED)
    webhook.async_unregister(hass, WEBHOOK_ENDED)
    for svc in ("unlock", "unlock_keep_call", "hangup", "simulate_call"):
        hass.services.async_remove(DOMAIN, svc)
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok


async def _start_call(hass: HomeAssistant, entry: ConfigEntry) -> None:
    store = hass.data[DOMAIN][entry.entry_id]
    data = store["data"]
    store["call_active"] = True
    notify = data.get(CONF_NOTIFY)
    if notify:
        domain, service = notify_service(notify)
        camera = data.get(CONF_CAMERA) or ""
        n_data: dict[str, Any] = {
            "ttl": 0,
            "priority": "high",
            "channel": "alarm_stream",
            "importance": "high",
            "tag": "domofon_call",
            "sticky": False,
            "timeout": 90,
            "url": "/domofon-sip/sip",
            "clickAction": "/domofon-sip/sip",
            "actions": [
                {"action": "DOMOFON_UNLOCK", "title": "Открыть дверь"},
                {"action": "DOMOFON_DISMISS", "title": "Сбросить"},
            ],
        }
        if camera:
            n_data["image"] = f"/api/camera_proxy/{camera}"
        await hass.services.async_call(
            domain,
            service,
            {
                "title": "Домофон — входящий вызов",
                "message": datetime.now().strftime("%H:%M:%S"),
                "data": n_data,
            },
            blocking=False,
        )
        await hass.services.async_call(
            domain, service, {"message": "command_screen_on"}, blocking=False
        )
    media = data.get(CONF_MEDIA_PC)
    if media:
        await hass.services.async_call(
            "media_player",
            "play_media",
            {
                "entity_id": media,
                "media_content_id": "/local/domofon/ringtone.mp3",
                "media_content_type": "music",
            },
            blocking=False,
        )
    _refresh_call(hass, entry)


async def _stop_ringtone(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await _hide_tablet(hass, entry)
    data = hass.data[DOMAIN][entry.entry_id]["data"]
    media = data.get(CONF_MEDIA_PC)
    if media:
        await hass.services.async_call(
            "media_player", "media_stop", {"entity_id": media}, blocking=False
        )


async def _clear_call(hass: HomeAssistant, entry: ConfigEntry) -> None:
    store = hass.data[DOMAIN][entry.entry_id]
    store["call_active"] = False
    await _stop_ringtone(hass, entry)
    _refresh_call(hass, entry)


async def _hide_tablet(hass: HomeAssistant, entry: ConfigEntry) -> None:
    notify = hass.data[DOMAIN][entry.entry_id]["data"].get(CONF_NOTIFY)
    if not notify:
        return
    domain, service = notify_service(notify)
    await hass.services.async_call(
        domain,
        service,
        {"message": "clear_notification", "data": {"tag": "domofon_call"}},
        blocking=False,
    )


async def _record_access(hass: HomeAssistant, entry: ConfigEntry, inner: dict) -> None:
    store = hass.data[DOMAIN][entry.entry_id]
    names = store["names"]
    who = access_who(inner, names)
    method = access_method(inner)
    now = datetime.now().strftime("%d.%m %H:%M:%S")
    ok = str(inner.get("Status")) in {"1", "True", "true"}
    row = {
        "time": now,
        "who": who,
        "method": method,
        "user_id": str(inner.get("UserID") or ""),
        "ok": ok,
    }
    store["last_who"] = who
    store["last_method"] = method
    store["last_user_id"] = row["user_id"]
    store["last_time"] = now
    store["last_line"] = f"{now} — {who} · {method}"
    store["entries"] = [row] + list(store.get("entries") or [])[:29]
    hass.bus.async_fire("domofon_access", row)


def _refresh_call(hass: HomeAssistant, entry: ConfigEntry) -> None:
    hass.bus.async_fire("domofon_call_update")
