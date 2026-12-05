"""Tests of entities and actions."""

from homeassistant.components.camera import async_get_image
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
import pytest

from .conftest import API, DOMAIN, setup_entry


def _entity(hass: HomeAssistant, key: str) -> str | None:
    """Find an entity by the unique key, independent of its translated name."""
    registry = er.async_get(hass)
    for entity in registry.entities.values():
        if entity.unique_id == f"TEST123_{key}":
            return entity.entity_id
    return None


def _device_id(hass: HomeAssistant) -> str:
    [entry] = hass.config_entries.async_entries(DOMAIN)
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return device.id


async def test_entities(hass: HomeAssistant, entry) -> None:
    """The state of the device is shown."""
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(_entity(hass, "video_signal")).state == "on"
    assert hass.states.get(_entity(hass, "power_led")).state == "on"
    assert hass.states.get(_entity(hass, "resolution")).state == "1920x1080"
    assert hass.states.get(_entity(hass, "memory_usage")).state == "40.0"
    assert _entity(hass, "screen").startswith("camera.")

    channel = hass.states.get(_entity(hass, "channel"))
    assert channel.state == "2 · server"
    assert channel.attributes["options"] == ["1", "2 · server", "3 · desktop"]

    media = hass.states.get(_entity(hass, "virtual_media"))
    assert media.state == "none"
    assert media.attributes["options"] == ["none", "Debian.iso", "rescue.iso"]


async def test_only_permitted_entities(hass: HomeAssistant, device) -> None:
    """A view-only token creates no controls."""
    device.data["auth/me"]["permissions"] = ["kvm.view"]
    await setup_entry(hass, device)
    for key in ("power", "force_off", "ctrl_alt_del", "channel", "virtual_media"):
        assert _entity(hass, key) is None, key


@pytest.mark.parametrize(
    ("domain", "key", "service", "data", "expected"),
    [
        ("button", "power", "press", {}, ("atx/power", {"type": "power"})),
        ("button", "force_off", "press", {}, ("atx/power", {"type": "off_hard"})),
        ("button", "reset", "press", {}, ("atx/power", {"type": "reset_hard"})),
        (
            "button",
            "wake_aa:bb:cc:dd:ee:ff",
            "press",
            {},
            ("wol/send", {"mac": "AA:BB:CC:DD:EE:FF"}),
        ),
        (
            "select",
            "channel",
            "select_option",
            {"option": "3 · desktop"},
            ("switch/2/channel", {"channel": 3}),
        ),
        (
            "select",
            "virtual_media",
            "select_option",
            {"option": "rescue.iso"},
            ("msd/mount", {"name": "rescue.iso", "cdrom": True, "readOnly": True}),
        ),
    ],
)
async def test_controls(
    hass: HomeAssistant, entry, device, domain, key, service, data, expected
) -> None:
    """Controls send exactly one command."""
    await hass.services.async_call(
        domain, service, {"entity_id": _entity(hass, key), **data}, blocking=True
    )
    assert device.posts() == [expected]


async def test_type_german_text(hass: HomeAssistant, entry, device) -> None:
    """Text is typed with the keys of the target layout."""
    await hass.services.async_call(
        DOMAIN,
        "send_text",
        {"device_id": _device_id(hass), "text": "Zy@", "layout": "de-DE"},
        blocking=True,
    )
    [(path, body)] = device.posts()
    assert path == "hid/paste"
    assert body["sequence"] == [
        ["ShiftLeft", "KeyY"],
        ["KeyZ"],
        ["AltRight", "KeyQ"],
    ]


async def test_mouse_click(hass: HomeAssistant, entry, device) -> None:
    """A click carries the position."""
    await hass.services.async_call(
        DOMAIN,
        "mouse_click",
        {"device_id": _device_id(hass), "x": 0.25, "y": 0.5},
        blocking=True,
    )
    assert device.posts() == [
        (
            "hid/events",
            {"type": "mouseButton", "button": "left", "toX": 0.25, "toY": 0.5},
        )
    ]


async def test_input_needs_permission(hass: HomeAssistant, device) -> None:
    """Without kvm.input nothing is sent."""
    device.data["auth/me"]["permissions"] = ["kvm.view"]
    await setup_entry(hass, device)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "send_keys",
            {"device_id": _device_id(hass), "keys": ["Enter"]},
            blocking=True,
        )
    assert device.posts() == []


async def test_command_failure_is_reported(hass: HomeAssistant, entry, device) -> None:
    """The message of the device reaches the user."""
    device.mock.clear_requests()
    device.mock.post(
        f"{API}/atx/power", status=503, json={"ok": False, "error": "not wired"}
    )
    with pytest.raises(HomeAssistantError) as error:
        await hass.services.async_call(
            "button", "press", {"entity_id": _entity(hass, "power")}, blocking=True
        )
    assert error.value.translation_placeholders == {"message": "not wired"}


async def test_expired_token_starts_reauth(hass: HomeAssistant, aioclient_mock) -> None:
    """An expired token asks for a new one."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from .conftest import DATA

    aioclient_mock.get(f"{API}/auth/me", status=401)
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id="TEST123")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert [flow["step_id"] for flow in hass.config_entries.flow.async_progress()] == [
        "reauth_confirm"
    ]


async def test_diagnostics_hide_secrets(hass: HomeAssistant, entry) -> None:
    """Neither token, address nor names leave Home Assistant."""
    from custom_components.ruepp_blikvm.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    result = str(await async_get_config_entry_diagnostics(hass, entry))
    for secret in ("secret-token", "blikvm.test", "TEST123", "AA:BB", "rescue.iso"):
        assert secret not in result


async def test_snapshot(hass: HomeAssistant, entry, device) -> None:
    """The camera returns the picture of the device."""
    device.mock.get(f"{API}/video/snapshot", content=b"jpeg-data")
    image = await async_get_image(hass, _entity(hass, "screen"))
    assert image.content == b"jpeg-data"
