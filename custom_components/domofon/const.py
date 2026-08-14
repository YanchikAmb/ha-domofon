"""Constants for the Domofon integration."""

from __future__ import annotations

DOMAIN = "domofon"

CONF_PANEL_HOST = "panel_host"
CONF_PANEL_USER = "panel_user"
CONF_PANEL_PASSWORD = "panel_password"
CONF_HA_HOST = "ha_host"
CONF_PUBLIC_HOST = "public_host"
CONF_SITE_NAME = "site_name"
CONF_SIP_PASSWORD = "sip_password"
CONF_AMI_PASSWORD = "ami_password"
CONF_PANEL_SIP_PASSWORD = "panel_sip_password"
CONF_CAMERA = "camera_entity"
CONF_NOTIFY = "notify_entity"
CONF_MEDIA_PC = "media_player_pc"
CONF_PC_USER = "pc_user_id"
CONF_TABLET_USER = "tablet_user_id"
CONF_ACCESS_MAP = "access_map"
CONF_LAN_PREFIX = "lan_prefix"

WEBHOOK_RING = "domofon_ring"
WEBHOOK_ANSWERED = "domofon_answered"
WEBHOOK_ENDED = "domofon_ended"

EXT_PC = "100"
EXT_TABLET = "105"
EXT_PANEL = "8001"
EXT_IN = "9901"

METHOD_NAMES = {
    "0": "пароль",
    "1": "карта",
    "2": "карта+пароль",
    "3": "пароль+карта",
    "4": "удалённо",
    "5": "кнопка выхода",
    "6": "отпечаток",
    "15": "лицо",
}
