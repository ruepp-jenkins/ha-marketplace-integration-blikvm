"""The screen of the controlled computer."""

from aiohttp import web
from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_aiohttp_proxy_stream
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import BlikvmError
from .coordinator import BlikvmConfigEntry, BlikvmCoordinator
from .entity import BlikvmEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BlikvmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the screen camera."""
    async_add_entities([BlikvmScreen(entry.runtime_data)])


class BlikvmScreen(BlikvmEntity, Camera):
    """Proxy the video of the device so the token stays in Home Assistant."""

    def __init__(self, coordinator: BlikvmCoordinator) -> None:
        """Initialize the camera."""
        BlikvmEntity.__init__(self, coordinator, "screen")
        Camera.__init__(self)

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return one still image."""
        try:
            return await self.coordinator.client.snapshot()
        except BlikvmError:
            return None

    async def handle_async_mjpeg_stream(
        self, request: web.Request
    ) -> web.StreamResponse | None:
        """Forward the MJPEG stream of the device."""
        try:
            stream = await self.coordinator.client.mjpeg()
        except BlikvmError as error:
            raise web.HTTPBadGateway from error
        try:
            return await async_aiohttp_proxy_stream(
                self.hass,
                request,
                stream.content,
                stream.headers.get("Content-Type"),
            )
        finally:
            stream.close()
