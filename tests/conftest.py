"""Fixtures: a fake BliKVM behind the mocked HTTP session."""

import copy
import json
from pathlib import Path

from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

DOMAIN = "ruepp_blikvm"
URL = "https://blikvm.test"
API = f"{URL}/api/v1"
DATA = {CONF_URL: URL, CONF_API_TOKEN: "secret-token", CONF_VERIFY_SSL: True}
FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "device.json").read_text(encoding="utf-8")
)
COMMANDS = (
    "atx/power",
    "wol/send",
    "switch/2/channel",
    "msd/mount",
    "msd/unmount",
    "hid/shortcuts",
    "hid/paste",
    "hid/events",
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load the integration from custom_components."""


class FakeDevice:
    """Answers of the device; change `data` before the setup."""

    def __init__(self, mock: AiohttpClientMocker) -> None:
        """Initialize with a complete device."""
        self.mock = mock
        self.data = copy.deepcopy(FIXTURE)

    def register(self) -> None:
        """Install all answers."""
        self.mock.clear_requests()
        for path, body in self.data.items():
            self.mock.get(f"{API}/{path}", json={"ok": True, "data": body})
        for path in COMMANDS:
            self.mock.post(f"{API}/{path}", json={"ok": True})

    def posts(self) -> list[tuple[str, dict]]:
        """Return the commands received."""
        return [
            (str(url).removeprefix(f"{API}/"), body)
            for method, url, body, _headers in self.mock.mock_calls
            if method == "POST"
        ]


@pytest.fixture
def device(aioclient_mock: AiohttpClientMocker) -> FakeDevice:
    """Return a fake device."""
    return FakeDevice(aioclient_mock)


async def setup_entry(hass: HomeAssistant, device: FakeDevice) -> MockConfigEntry:
    """Set up the integration against the fake device."""
    device.register()
    config_entry = MockConfigEntry(
        domain=DOMAIN, data=DATA, unique_id="TEST123", title="KVM"
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.fixture
async def entry(hass: HomeAssistant, device: FakeDevice) -> MockConfigEntry:
    """Return a set up device with all permissions."""
    return await setup_entry(hass, device)
