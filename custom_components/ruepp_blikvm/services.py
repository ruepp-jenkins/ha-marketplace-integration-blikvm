"""Actions for keyboard and mouse input."""

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
import voluptuous as vol

from .const import DOMAIN, PERMISSION_INPUT
from .coordinator import BlikvmCoordinator
from .keyboard import KEY_CODES, LAYOUTS, text_to_sequence

# The device accepts at most this many key chords in one request.
MAX_CHORDS = 1024

POSITION = vol.All(vol.Coerce(float), vol.Range(min=0, max=1))
DEVICE = {vol.Required(ATTR_DEVICE_ID): cv.string}

SEND_TEXT = vol.Schema(
    {
        **DEVICE,
        vol.Required("text"): vol.All(cv.string, vol.Length(min=1, max=MAX_CHORDS)),
        vol.Optional("layout", default="en-US"): vol.In(list(LAYOUTS)),
    }
)
SEND_KEYS = vol.Schema(
    {
        **DEVICE,
        vol.Required("keys"): vol.All(
            cv.ensure_list, vol.Length(min=1, max=14), [vol.In(KEY_CODES)]
        ),
    }
)
MOUSE_CLICK = vol.Schema(
    {
        **DEVICE,
        vol.Optional("button", default="left"): vol.In(["left", "middle", "right"]),
        vol.Inclusive("x", "position"): POSITION,
        vol.Inclusive("y", "position"): POSITION,
    }
)
MOUSE_SCROLL = vol.Schema(
    {
        **DEVICE,
        vol.Required("delta"): vol.All(vol.Coerce(int), vol.Range(min=-127, max=127)),
    }
)


def _invalid(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders=placeholders,
    )


def _entry_ids(device: dr.DeviceEntry) -> set[str]:
    """Return the config entries of a device, on old and new Home Assistant."""
    # Home Assistant 2026.12 replaced the set with a single ID.
    if hasattr(device, "config_entry_id"):
        return {device.config_entry_id}
    return device.config_entries


def _coordinator(call: ServiceCall) -> BlikvmCoordinator:
    """Return the loaded device of the call, if its token allows input."""
    device = dr.async_get(call.hass).async_get(call.data[ATTR_DEVICE_ID])
    for entry_id in _entry_ids(device) if device else ():
        entry = call.hass.config_entries.async_get_entry(entry_id)
        if entry and entry.domain == DOMAIN and entry.state is ConfigEntryState.LOADED:
            coordinator = entry.runtime_data
            if PERMISSION_INPUT not in coordinator.data.permissions:
                raise _invalid("missing_input")
            return coordinator
    raise _invalid("unknown_device")


async def _send_text(call: ServiceCall) -> None:
    coordinator = _coordinator(call)
    try:
        sequence = text_to_sequence(call.data["text"], call.data["layout"])
    except ValueError as error:
        raise _invalid("unsupported_character", character=str(error)) from error
    if len(sequence) > MAX_CHORDS:
        raise _invalid("text_too_long")
    await coordinator.async_command(coordinator.client.type_keys(sequence))


async def _send_keys(call: ServiceCall) -> None:
    coordinator = _coordinator(call)
    await coordinator.async_command(coordinator.client.press_keys(call.data["keys"]))


async def _mouse_click(call: ServiceCall) -> None:
    coordinator = _coordinator(call)
    event = {"type": "mouseButton", "button": call.data["button"]}
    if "x" in call.data:
        event |= {"toX": call.data["x"], "toY": call.data["y"]}
    await coordinator.async_command(coordinator.client.hid_event(event))


async def _mouse_scroll(call: ServiceCall) -> None:
    coordinator = _coordinator(call)
    event = {"type": "mouseWheel", "deltaX": 0, "deltaY": call.data["delta"]}
    await coordinator.async_command(coordinator.client.hid_event(event))


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""
    for name, handler, schema in (
        ("send_text", _send_text, SEND_TEXT),
        ("send_keys", _send_keys, SEND_KEYS),
        ("mouse_click", _mouse_click, MOUSE_CLICK),
        ("mouse_scroll", _mouse_scroll, MOUSE_SCROLL),
    ):
        hass.services.async_register(DOMAIN, name, handler, schema=schema)
