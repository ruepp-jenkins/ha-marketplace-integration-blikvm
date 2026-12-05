"""Signals and LEDs of a BliKVM device."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BlikvmConfigEntry, BlikvmCoordinator, BlikvmData
from .entity import BlikvmEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class BlikvmBinaryDescription(BinarySensorEntityDescription):
    """Describe one binary sensor."""

    value: Callable[[BlikvmData], bool | None]
    needs_atx: bool = False


def _usb_connected(data: BlikvmData) -> bool | None:
    """Return whether the computer has configured the USB keyboard and mouse."""
    state = data.session.get("hidStatus", {}).get("connection", {}).get("usbState")
    return None if state is None else state == "configured"


DESCRIPTIONS = (
    BlikvmBinaryDescription(
        key="video_signal",
        value=lambda data: data.session.get("videoStatus", {}).get("sourceOnline"),
    ),
    BlikvmBinaryDescription(
        key="usb_connected",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        value=_usb_connected,
    ),
    BlikvmBinaryDescription(
        key="power_led",
        device_class=BinarySensorDeviceClass.POWER,
        needs_atx=True,
        value=lambda data: data.session.get("atxStatus", {}).get("ledPwr"),
    ),
    BlikvmBinaryDescription(
        key="disk_led",
        needs_atx=True,
        value=lambda data: data.session.get("atxStatus", {}).get("ledHDD"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BlikvmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        BlikvmBinarySensor(coordinator, description)
        for description in DESCRIPTIONS
        if not description.needs_atx or coordinator.data.atx_enabled
    )


class BlikvmBinarySensor(BlikvmEntity, BinarySensorEntity):
    """One on/off state of the device."""

    entity_description: BlikvmBinaryDescription

    def __init__(
        self, coordinator: BlikvmCoordinator, description: BlikvmBinaryDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the state."""
        return self.entity_description.value(self.coordinator.data)
