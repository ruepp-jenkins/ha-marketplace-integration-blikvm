"""Status values of a BliKVM device."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfInformation,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import PERMISSION_MEDIA
from .coordinator import BlikvmConfigEntry, BlikvmCoordinator, BlikvmData
from .entity import BlikvmEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class BlikvmSensorDescription(SensorEntityDescription):
    """Describe one sensor."""

    value: Callable[[BlikvmData], float | int | str | datetime | None]
    permission: str | None = None


def _system(data: BlikvmData, key: str):
    return data.session.get("systemInfo", {}).get(key)


def _video(data: BlikvmData, key: str):
    return data.session.get("videoStatus", {}).get(key)


def _memory(data: BlikvmData) -> float | None:
    """Return the used memory in percent."""
    memory = data.session.get("system", {}).get("mem", {})
    total, available = memory.get("total"), memory.get("actual")
    if not total or available is None:
        return None
    return round((total - available) / total * 100, 1)


def _resolution(data: BlikvmData) -> str | None:
    width, height = _video(data, "width"), _video(data, "height")
    return f"{width}x{height}" if width and height else None


def _expiry(data: BlikvmData) -> datetime | None:
    expires = data.token_expires
    return datetime.fromtimestamp(expires, UTC) if expires else None


DESCRIPTIONS = (
    BlikvmSensorDescription(
        key="cpu_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda data: _system(data, "temperature"),
    ),
    BlikvmSensorDescription(
        key="cpu_usage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=lambda data: _system(data, "cpuUsagePercent"),
    ),
    BlikvmSensorDescription(
        key="memory_usage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=_memory,
    ),
    BlikvmSensorDescription(
        key="media_free",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIGABYTES,
        suggested_display_precision=1,
        permission=PERMISSION_MEDIA,
        value=lambda data: data.media.get("storage", {}).get("avail"),
    ),
    BlikvmSensorDescription(
        key="resolution",
        value=_resolution,
    ),
    BlikvmSensorDescription(
        key="frame_rate",
        native_unit_of_measurement="fps",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=lambda data: _video(data, "capturedFps"),
    ),
    BlikvmSensorDescription(
        key="clients",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda data: _system(data, "clientsConnected"),
    ),
    BlikvmSensorDescription(
        key="token_expires",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=_expiry,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BlikvmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        BlikvmSensor(coordinator, description)
        for description in DESCRIPTIONS
        if description.permission is None
        or description.permission in coordinator.data.permissions
    ]
    entities.append(BlikvmLastBoot(coordinator))
    async_add_entities(entities)


class BlikvmSensor(BlikvmEntity, SensorEntity):
    """One value of the device."""

    entity_description: BlikvmSensorDescription

    def __init__(
        self, coordinator: BlikvmCoordinator, description: BlikvmSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        """Return the value."""
        return self.entity_description.value(self.coordinator.data)


class BlikvmLastBoot(BlikvmEntity, SensorEntity):
    """When the BliKVM was started."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: BlikvmCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "last_boot")
        self._boot: datetime | None = None

    @property
    def native_value(self) -> datetime | None:
        """Return the boot time, ignoring jitter between polls."""
        uptime = _system(self.coordinator.data, "uptimeSeconds")
        if uptime is None:
            return None
        boot = dt_util.utcnow() - timedelta(seconds=uptime)
        if self._boot is None or abs(boot - self._boot) > timedelta(seconds=60):
            self._boot = boot.replace(microsecond=0)
        return self._boot
