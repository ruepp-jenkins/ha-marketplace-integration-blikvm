"""Set up a BliKVM device in the user interface."""

from collections.abc import Mapping
from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol
from yarl import URL

from .api import (
    BlikvmAuthError,
    BlikvmCertificateError,
    BlikvmClient,
    BlikvmError,
)
from .const import (
    DOMAIN,
    PERMISSION_FORCE,
    PERMISSION_INPUT,
    PERMISSION_MEDIA,
    PERMISSION_POWER,
    PERMISSION_SWITCH,
    PERMISSION_VIEW,
)

# Passed to the translations: Home Assistant does not allow them in the texts.
PLACEHOLDERS = {
    "view": PERMISSION_VIEW,
    "input": PERMISSION_INPUT,
    "power": PERMISSION_POWER,
    "force": PERMISSION_FORCE,
    "media": PERMISSION_MEDIA,
    "switch": PERMISSION_SWITCH,
}

URL_FIELD = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))
TOKEN_FIELD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def normalize_url(value: str) -> str | None:
    """Reduce the input to scheme, host and port."""
    value = value.strip()
    if "://" not in value:
        value = f"https://{value}"
    try:
        url = URL(value)
        if url.scheme not in ("http", "https") or not url.host:
            return None
        return str(url.origin())
    except ValueError:
        return None


class BlikvmConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle setup, reconfiguration and token renewal."""

    VERSION = 1

    async def _async_check(self, data: dict[str, Any]) -> tuple[str | None, str | None]:
        """Return the unique ID of the device or an error key."""
        session = async_get_clientsession(self.hass, verify_ssl=data[CONF_VERIFY_SSL])
        client = BlikvmClient(session, data[CONF_URL], data[CONF_API_TOKEN])
        try:
            me = await client.me()
            if me.get("authEnabled") is not False and PERMISSION_VIEW not in (
                me.get("permissions") or []
            ):
                return None, "missing_view"
            status = await client.session_status()
        except BlikvmAuthError:
            return None, "invalid_auth"
        except BlikvmCertificateError:
            return None, "invalid_certificate"
        except BlikvmError:
            return None, "cannot_connect"
        serial = status.get("system", {}).get("board", {}).get("serial")
        return serial or data[CONF_URL], None

    async def _async_connection_step(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Handle the form for a new or changed connection."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry() if step_id == "reconfigure" else None
        if user_input is not None:
            url = normalize_url(user_input[CONF_URL])
            if url is None:
                errors[CONF_URL] = "invalid_url"
            else:
                data = {**user_input, CONF_URL: url}
                unique_id, error = await self._async_check(data)
                if error:
                    errors["base"] = error
                else:
                    await self.async_set_unique_id(unique_id)
                    if entry:
                        self._abort_if_unique_id_mismatch()
                        return self.async_update_reload_and_abort(
                            entry, data_updates=data
                        )
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=f"Ruepp BliKVM ({URL(url).host})", data=data
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_URL): URL_FIELD,
                vol.Required(CONF_API_TOKEN): TOKEN_FIELD,
                vol.Required(CONF_VERIFY_SSL, default=True): bool,
            }
        )
        suggested = dict(user_input or (entry.data if entry else {}))
        # Never send a stored token back to the browser.
        suggested.pop(CONF_API_TOKEN, None)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a device."""
        return await self._async_connection_step("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change address, token or certificate check."""
        return await self._async_connection_step("reconfigure", user_input)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start the renewal of an expired token."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new token."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            data = {**entry.data, **user_input}
            unique_id, error = await self._async_check(data)
            if error:
                errors["base"] = error
            else:
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_TOKEN): TOKEN_FIELD}),
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )
