"""Diagnostics without secrets and network details."""

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant

from .coordinator import BlikvmConfigEntry

TO_REDACT = {
    CONF_API_TOKEN,
    CONF_URL,
    "serial",
    "hostname",
    "network",
    "mac",
    "name",
    "title",
    "images",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BlikvmConfigEntry
) -> dict[str, Any]:
    """Return the state of one device."""
    data = asdict(entry.runtime_data.data)
    data["permissions"] = sorted(data["permissions"])
    return async_redact_data({"entry": dict(entry.data), "data": data}, TO_REDACT)
