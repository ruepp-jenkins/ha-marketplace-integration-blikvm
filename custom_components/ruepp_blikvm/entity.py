"""Base class of all BliKVM entities."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BlikvmCoordinator


class BlikvmEntity(CoordinatorEntity[BlikvmCoordinator]):
    """An entity of one BliKVM device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BlikvmCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        system = coordinator.data.session.get("system", {})
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            manufacturer="BliKVM",
            model=system.get("board", {}).get("model"),
            name=entry.title,
            sw_version=system.get("os", {}).get("release"),
            configuration_url=coordinator.client.url,
        )
