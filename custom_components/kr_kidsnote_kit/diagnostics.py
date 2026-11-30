"""Diagnostics support for KR Kidsnote Kit with sensitive data redaction."""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_PASSWORD,
    CONF_SESSION_COOKIE,
    CONF_USERNAME,
    DOMAIN,
)

TO_REDACT = {
    CONF_USERNAME,
    CONF_PASSWORD,
    CONF_SESSION_COOKIE,
    "token",
    "sessionid",
    "cookie",
    "password",
    "username",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry with all secrets redacted."""
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    coordinator = entry_data.get("coordinator")
    snapshot = coordinator.controller.snapshot() if coordinator else {}
    return {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "backup_snapshot": async_redact_data(snapshot, TO_REDACT),
        "metrics": {
            "total_records": (coordinator.data or {}).get("total_records", 0) if coordinator else 0,
            "counts_by_kind": (coordinator.data or {}).get("counts_by_kind", {}) if coordinator else {},
            "state": ((coordinator.data or {}).get("status") or {}).get("state", "idle")
            if coordinator
            else "idle",
        },
    }
