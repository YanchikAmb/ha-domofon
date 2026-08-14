"""Helpers."""

from __future__ import annotations

from typing import Any

from .const import METHOD_NAMES


def as_user_id(value: Any) -> str:
    if isinstance(value, list) and value:
        return as_user_id(value[0])
    if isinstance(value, dict):
        return str(value.get("id") or value.get("user_id") or "")
    return str(value or "")


def parse_access_map(raw: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in (raw or "").split(","):
        part = part.strip()
        if ":" not in part:
            continue
        uid, name = part.split(":", 1)
        out[uid.strip()] = name.strip()
    return out


def access_who(data: dict[str, Any], names: dict[str, str]) -> str:
    uid = str(data.get("UserID") or "")
    card = str(data.get("CardName") or "").strip()
    return names.get(uid) or card or (f"ID {uid}" if uid else "удалённо")


def access_method(data: dict[str, Any]) -> str:
    raw = str(data.get("Method") or "")
    return METHOD_NAMES.get(raw, f"метод {raw}")


def notify_service(entity_id: str) -> tuple[str, str]:
    """notify.mobile_app_x → ('notify', 'mobile_app_x')."""
    eid = entity_id.replace("notify.", "", 1) if entity_id.startswith("notify.") else entity_id
    return "notify", eid


def browser_id_from_media(entity_id: str | None) -> str | None:
    if not entity_id:
        return None
    name = entity_id.split(".", 1)[-1]
    if name.startswith("browser_mod_"):
        return name
    return None
