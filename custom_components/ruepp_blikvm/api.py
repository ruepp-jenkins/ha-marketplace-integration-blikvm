"""Client for the REST API of the BliKVM Go backend."""

import asyncio
from typing import Any

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout

TIMEOUT = ClientTimeout(total=15)
# The video stream never ends: only connecting and silence time out.
STREAM_TIMEOUT = ClientTimeout(total=None, connect=15, sock_read=30)


class BlikvmError(Exception):
    """Any failure while talking to the device."""


class BlikvmConnectionError(BlikvmError):
    """The device cannot be reached."""


class BlikvmCertificateError(BlikvmConnectionError):
    """The TLS certificate of the device is not trusted."""


class BlikvmAuthError(BlikvmError):
    """The API token is invalid, expired or revoked."""


class BlikvmApiError(BlikvmError):
    """The device refused or failed a request."""


class BlikvmClient:
    """Talk to one BliKVM device with an API token."""

    def __init__(self, session: ClientSession, url: str, token: str) -> None:
        """Initialize the client."""
        self.url = url.rstrip("/")
        self._session = session
        # Redirects are refused below so the token never reaches another host.
        self._headers = {"Authorization": f"Bearer {token}"}

    async def _open(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        limits: ClientTimeout = TIMEOUT,
    ) -> ClientResponse:
        """Send a request and check the status. The caller releases the response."""
        try:
            response = await self._session.request(
                method,
                f"{self.url}/api/v1/{path}",
                json=payload,
                headers=self._headers,
                timeout=limits,
                allow_redirects=False,
            )
        except ClientError as error:
            if "certificate" in str(error).lower():
                raise BlikvmCertificateError(str(error)) from error
            raise BlikvmConnectionError(str(error)) from error
        except (TimeoutError, asyncio.CancelledError) as error:
            if isinstance(error, asyncio.CancelledError):
                raise
            raise BlikvmConnectionError("Timeout") from error

        if response.status < 300:
            return response
        try:
            if response.status == 401:
                raise BlikvmAuthError("The API token was rejected")
            try:
                message = (await response.json(content_type=None))["error"]
            except ClientError, ValueError, KeyError, TypeError:
                message = f"HTTP {response.status}"
            raise BlikvmApiError(str(message))
        finally:
            response.release()

    async def _json(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> Any:
        """Send a request and return the `data` of the answer."""
        response = await self._open(method, path, payload)
        try:
            body = await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as error:
            raise BlikvmApiError("The device sent an invalid answer") from error
        finally:
            response.release()
        if not isinstance(body, dict) or not body.get("ok"):
            raise BlikvmApiError("The device reported a failure")
        return body.get("data") or {}

    async def me(self) -> dict[str, Any]:
        """Return the account, permissions and expiry of the token."""
        return await self._json("GET", "auth/me")

    async def session_status(self) -> dict[str, Any]:
        """Return the state of system, video, USB and ATX."""
        return await self._json("GET", "session/status")

    async def switch_state(self) -> dict[str, Any]:
        """Return the state of the KVM switch."""
        return await self._json("GET", "switch")

    async def media_state(self) -> dict[str, Any]:
        """Return the virtual media state."""
        return await self._json("GET", "msd/state")

    async def media_images(self) -> list[dict[str, Any]]:
        """Return the stored images."""
        return (await self._json("GET", "msd/images")).get("items") or []

    async def wol_devices(self) -> list[dict[str, str]]:
        """Return the Wake-on-LAN targets saved on the device."""
        return (await self._json("GET", "wol")).get("items") or []

    async def wake(self, mac: str) -> None:
        """Send a Wake-on-LAN packet."""
        await self._json("POST", "wol/send", {"mac": mac})

    async def atx(self, action: str) -> None:
        """Press a button: `power`, `off_hard` or `reset_hard`."""
        await self._json("POST", "atx/power", {"type": action})

    async def select_channel(self, switch_id: int, channel: int) -> None:
        """Switch the KVM switch to a channel."""
        await self._json("POST", f"switch/{switch_id}/channel", {"channel": channel})

    async def mount(self, name: str) -> None:
        """Mount a stored image as a read-only CD-ROM."""
        await self._json(
            "POST", "msd/mount", {"name": name, "cdrom": True, "readOnly": True}
        )

    async def unmount(self) -> None:
        """Remove the mounted image."""
        await self._json("POST", "msd/unmount", {})

    async def press_keys(self, keys: list[str]) -> None:
        """Press keys together and release them."""
        await self._json("POST", "hid/shortcuts", {"shortcuts": keys})

    async def type_keys(self, sequence: list[list[str]]) -> None:
        """Press a sequence of key chords."""
        await self._json("POST", "hid/paste", {"sequence": sequence, "delay": 20})

    async def hid_event(self, event: dict[str, Any]) -> None:
        """Send one mouse or keyboard event."""
        await self._json("POST", "hid/events", event)

    async def snapshot(self) -> bytes:
        """Return one JPEG of the screen."""
        response = await self._open("GET", "video/snapshot")
        try:
            return await response.read()
        except (ClientError, TimeoutError) as error:
            raise BlikvmConnectionError(str(error)) from error
        finally:
            response.release()

    async def mjpeg(self) -> ClientResponse:
        """Open the MJPEG stream. The caller releases the response."""
        return await self._open("GET", "stream/mjpeg", limits=STREAM_TIMEOUT)
