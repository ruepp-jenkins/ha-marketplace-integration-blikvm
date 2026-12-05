"""Tests of setup, reconfiguration and token renewal."""

from homeassistant import config_entries
from homeassistant.const import CONF_API_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest

from custom_components.ruepp_blikvm.config_flow import normalize_url

from .conftest import API, DATA, DOMAIN, URL


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" blikvm.test/ ", URL),
        ("https://user:pw@blikvm.test/page?x=1", URL),
        ("http://192.168.1.2:8080/", "http://192.168.1.2:8080"),
        ("ftp://blikvm.test", None),
        ("https://", None),
    ],
)
def test_normalize_url(value: str, expected: str | None) -> None:
    """Only scheme, host and port are kept."""
    assert normalize_url(value) == expected


async def _submit(hass: HomeAssistant, data: dict) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(result["flow_id"], data)


async def test_user_flow(hass: HomeAssistant, device) -> None:
    """The serial number identifies the device."""
    device.register()
    result = await _submit(hass, DATA)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == DATA
    assert result["result"].unique_id == "TEST123"


@pytest.mark.parametrize(
    ("status", "error"), [(401, "invalid_auth"), (500, "cannot_connect")]
)
async def test_user_flow_errors(
    hass: HomeAssistant, aioclient_mock, status: int, error: str
) -> None:
    """Failures are explained."""
    aioclient_mock.get(f"{API}/auth/me", status=status)
    result = await _submit(hass, DATA)
    assert result["errors"] == {"base": error}


async def test_missing_view_permission(hass: HomeAssistant, device) -> None:
    """A token without the view permission is useless."""
    device.data["auth/me"]["permissions"] = []
    device.register()
    result = await _submit(hass, DATA)
    assert result["errors"] == {"base": "missing_view"}


async def test_reauth(hass: HomeAssistant, entry) -> None:
    """A new token replaces the expired one."""
    result = await entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_TOKEN: "new-token"}
    )
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_API_TOKEN] == "new-token"
