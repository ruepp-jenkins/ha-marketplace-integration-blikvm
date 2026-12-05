"""ATX buttons, shortcuts and Wake-on-LAN."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import BlikvmClient
from .const import (
    PERMISSION_FORCE,
    PERMISSION_INPUT,
    PERMISSION_POWER,
)
from .coordinator import BlikvmConfigEntry, BlikvmCoordinator
from .entity import BlikvmEntity

# Commands to one device must not overlap.
PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class BlikvmButtonDescription(ButtonEntityDescription):
    """Describe one button."""

    press: Callable[[BlikvmClient], Awaitable[None]]
    permission: str
    needs_atx: bool = False


DESCRIPTIONS = (
    BlikvmButtonDescription(
        key="power",
        permission=PERMISSION_POWER,
        needs_atx=True,
        press=lambda client: client.atx("power"),
    ),
    BlikvmButtonDescription(
        key="force_off",
        permission=PERMISSION_FORCE,
        needs_atx=True,
        press=lambda client: client.atx("off_hard"),
    ),
    BlikvmButtonDescription(
        key="reset",
        permission=PERMISSION_FORCE,
        needs_atx=True,
        press=lambda client: client.atx("reset_hard"),
    ),
    BlikvmButtonDescription(
        key="ctrl_alt_del",
        permission=PERMISSION_INPUT,
        press=lambda client: client.press_keys(["ControlLeft", "AltLeft", "Delete"]),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BlikvmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons, including Wake-on-LAN targets added later."""
    coordinator = entry.runtime_data
    data = coordinator.data
    async_add_entities(
        BlikvmButton(coordinator, description)
        for description in DESCRIPTIONS
        if description.permission in data.permissions
        and (not description.needs_atx or data.atx_enabled)
    )
    if PERMISSION_POWER not in data.permissions:
        return

    known: set[str] = set()

    @callback
    def add_wake_buttons() -> None:
        new = {item["mac"]: item for item in coordinator.data.wol}
        async_add_entities(
            BlikvmWakeButton(coordinator, mac, item.get("name") or mac)
            for mac, item in new.items()
            if mac not in known
        )
        known.update(new)

    add_wake_buttons()
    entry.async_on_unload(coordinator.async_add_listener(add_wake_buttons))


class BlikvmButton(BlikvmEntity, ButtonEntity):
    """A button of the device."""

    entity_description: BlikvmButtonDescription

    def __init__(
        self, coordinator: BlikvmCoordinator, description: BlikvmButtonDescription
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Run the command."""
        await self.coordinator.async_command(
            self.entity_description.press(self.coordinator.client)
        )


class BlikvmWakeButton(BlikvmEntity, ButtonEntity):
    """Wake one computer saved on the device."""

    def __init__(self, coordinator: BlikvmCoordinator, mac: str, name: str) -> None:
        """Initialize the button."""
        super().__init__(coordinator, f"wake_{mac.lower()}")
        self._attr_translation_key = "wake"
        self._attr_translation_placeholders = {"name": name}
        self._mac = mac

    @property
    def available(self) -> bool:
        """Return whether the target still exists on the device."""
        return super().available and any(
            item["mac"] == self._mac for item in self.coordinator.data.wol
        )

    async def async_press(self) -> None:
        """Send the magic packet."""
        await self.coordinator.async_command(self.coordinator.client.wake(self._mac))
