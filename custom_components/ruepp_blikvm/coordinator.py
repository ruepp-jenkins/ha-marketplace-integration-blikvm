"""Poll one BliKVM device."""

from dataclasses import dataclass, field
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BlikvmApiError, BlikvmAuthError, BlikvmClient, BlikvmError
from .const import (
    DOMAIN,
    PERMISSION_MEDIA,
    PERMISSION_VIEW,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type BlikvmConfigEntry = ConfigEntry[BlikvmCoordinator]


@dataclass
class BlikvmData:
    """Everything read in one poll."""

    permissions: frozenset[str]
    token_expires: int | None
    session: dict[str, Any]
    switch: dict[str, Any] = field(default_factory=dict)
    media: dict[str, Any] = field(default_factory=dict)
    images: list[dict[str, Any]] = field(default_factory=list)
    wol: list[dict[str, str]] = field(default_factory=list)

    @property
    def active_switch(self) -> dict[str, Any] | None:
        """Return the configured KVM switch, if one is enabled."""
        if not self.switch.get("isActive"):
            return None
        wanted = self.switch.get("activeSwitchId")
        return next(
            (item for item in self.switch.get("items", []) if item.get("id") == wanted),
            None,
        )

    @property
    def atx_enabled(self) -> bool:
        """Return whether ATX is enabled on the device."""
        return bool(self.session.get("atxStatus", {}).get("isActive"))


class BlikvmCoordinator(DataUpdateCoordinator[BlikvmData]):
    """Fetch the state of one device."""

    config_entry: BlikvmConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: BlikvmConfigEntry, client: BlikvmClient
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client

    async def _optional(self, request, fallback):
        """Keep the device usable when one optional part fails."""
        try:
            return await request()
        except BlikvmApiError as error:
            _LOGGER.debug("Optional request failed: %s", error)
            return fallback

    async def _async_update_data(self) -> BlikvmData:
        """Read the device state."""
        client = self.client
        try:
            me = await client.me()
            permissions = frozenset(me.get("permissions") or [])
            if (
                me.get("authEnabled") is not False
                and PERMISSION_VIEW not in permissions
            ):
                raise ConfigEntryAuthFailed(
                    translation_domain=DOMAIN, translation_key="missing_view"
                )
            data = BlikvmData(
                permissions=permissions,
                token_expires=me.get("exp"),
                session=await client.session_status(),
                switch=await self._optional(client.switch_state, {}),
                wol=await self._optional(client.wol_devices, []),
            )
            if PERMISSION_MEDIA in permissions:
                data.media = await self._optional(client.media_state, {})
                data.images = await self._optional(client.media_images, [])
        except BlikvmAuthError as error:
            raise ConfigEntryAuthFailed(str(error)) from error
        except BlikvmError as error:
            raise UpdateFailed(str(error)) from error
        return data

    async def async_command(self, request) -> None:
        """Run a command, report failures to the user and refresh the state."""
        try:
            await request
        except BlikvmAuthError as error:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="request_failed",
                translation_placeholders={"message": str(error)},
            ) from error
        except BlikvmError as error:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="request_failed",
                translation_placeholders={"message": str(error)},
            ) from error
        await self.async_request_refresh()
