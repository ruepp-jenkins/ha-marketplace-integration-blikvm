"""KVM switch channel and virtual media."""

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    FLASH_DISK_IMAGE,
    NO_MEDIA,
    PERMISSION_MEDIA,
    PERMISSION_SWITCH,
)
from .coordinator import BlikvmConfigEntry, BlikvmCoordinator
from .entity import BlikvmEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BlikvmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the selects the device and the token support."""
    coordinator = entry.runtime_data
    data = coordinator.data
    entities: list[SelectEntity] = []
    if PERMISSION_SWITCH in data.permissions and data.active_switch:
        entities.append(BlikvmChannelSelect(coordinator))
    if PERMISSION_MEDIA in data.permissions and data.media:
        entities.append(BlikvmMediaSelect(coordinator))
    async_add_entities(entities)


def channel_label(channel: dict) -> str:
    """Return a unique label: the number and the name given on the device."""
    number = str(channel["id"])
    title = (channel.get("title") or "").strip()
    return number if title in ("", number) else f"{number} · {title}"


class BlikvmChannelSelect(BlikvmEntity, SelectEntity):
    """The computer shown by the KVM switch."""

    def __init__(self, coordinator: BlikvmCoordinator) -> None:
        """Initialize the select."""
        super().__init__(coordinator, "channel")

    @property
    def _channels(self) -> dict[str, int]:
        switch = self.coordinator.data.active_switch or {}
        return {channel_label(item): item["id"] for item in switch.get("channels", [])}

    @property
    def available(self) -> bool:
        """Return whether a switch is still configured."""
        return super().available and self.coordinator.data.active_switch is not None

    @property
    def options(self) -> list[str]:
        """Return all channels."""
        return list(self._channels)

    @property
    def current_option(self) -> str | None:
        """Return the channel, only if the switch confirmed it."""
        switch = self.coordinator.data.active_switch or {}
        if switch.get("channelStatus") != "confirmed":
            return None
        active = switch.get("activeChannel")
        return next(
            (label for label, number in self._channels.items() if number == active),
            None,
        )

    async def async_select_option(self, option: str) -> None:
        """Switch to the channel."""
        switch = self.coordinator.data.active_switch
        await self.coordinator.async_command(
            self.coordinator.client.select_channel(switch["id"], self._channels[option])
        )


class BlikvmMediaSelect(BlikvmEntity, SelectEntity):
    """The image offered to the computer as a CD-ROM."""

    def __init__(self, coordinator: BlikvmCoordinator) -> None:
        """Initialize the select."""
        super().__init__(coordinator, "virtual_media")

    @property
    def _mounted(self) -> str:
        return self.coordinator.data.media.get("mounted", {}).get("name") or NO_MEDIA

    @property
    def options(self) -> list[str]:
        """Return the stored images and the choice to mount nothing."""
        names = sorted(
            (
                item["name"]
                for item in self.coordinator.data.images
                if item.get("kind") == "image" and item["name"] != FLASH_DISK_IMAGE
            ),
            key=str.lower,
        )
        mounted = self._mounted
        if mounted != NO_MEDIA and mounted not in names:
            names.append(mounted)
        return [NO_MEDIA, *names]

    @property
    def current_option(self) -> str:
        """Return the mounted image."""
        return self._mounted

    async def async_select_option(self, option: str) -> None:
        """Mount the image, or unmount."""
        client = self.coordinator.client
        if option == NO_MEDIA:
            await self.coordinator.async_command(client.unmount())
            return
        if self._mounted not in (NO_MEDIA, option):
            await self.coordinator.async_command(client.unmount())
        await self.coordinator.async_command(client.mount(option))
