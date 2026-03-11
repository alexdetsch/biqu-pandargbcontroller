"""WebSocket client for the Biqu Panda RGB Controller."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable

import aiohttp

from .const import RECONNECT_INTERVAL, WS_PATH

_LOGGER = logging.getLogger(__name__)


class PandaRgbClient:
    """Manages the WebSocket connection to the Panda RGB Controller."""

    def __init__(self, host: str) -> None:
        """Initialize the client."""
        self.host = host
        self.on: bool = False
        self.current_mode: int = 0
        self.list2: list[dict[str, Any]] = []
        self.warning_override: int = 0
        self.safe_current_mode: int = 0
        self.danger_current_mode: int = 0
        self.available: bool = False
        self.fw_version: str | None = None
        self.img_version: str | None = None

        self._callbacks: list[Callable[[], None]] = []
        self._session: aiohttp.ClientSession | None = None
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._listen_task: asyncio.Task | None = None
        self._running: bool = False
        self._send_lock = asyncio.Lock()

    @property
    def ws_url(self) -> str:
        """Return the WebSocket URL."""
        return f"ws://{self.host}{WS_PATH}"

    def register_callback(self, callback: Callable[[], None]) -> None:
        """Register a callback for state updates."""
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable[[], None]) -> None:
        """Remove a registered callback."""
        self._callbacks.remove(callback)

    def _notify_callbacks(self) -> None:
        """Notify all registered callbacks."""
        for callback in self._callbacks:
            callback()

    async def connect(self) -> None:
        """Start the WebSocket connection."""
        self._running = True
        self._listen_task = asyncio.ensure_future(self._listen_loop())

    async def disconnect(self) -> None:
        """Disconnect from the WebSocket."""
        self._running = False
        if self._listen_task is not None:
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
            self._listen_task = None
        await self._close_ws()

    async def _close_ws(self) -> None:
        """Close WebSocket and session."""
        if self._ws is not None and not self._ws.closed:
            await self._ws.close()
        self._ws = None
        if self._session is not None and not self._session.closed:
            await self._session.close()
        self._session = None

    async def _listen_loop(self) -> None:
        """Maintain the WebSocket connection and process messages."""
        while self._running:
            try:
                await self._close_ws()
                self._session = aiohttp.ClientSession()
                self._ws = await self._session.ws_connect(self.ws_url, timeout=10)
                self.available = True
                self._notify_callbacks()
                _LOGGER.info("Connected to Panda RGB Controller at %s", self.host)

                async for msg in self._ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        try:
                            data = json.loads(msg.data)
                            self._process_message(data)
                        except json.JSONDecodeError:
                            _LOGGER.warning("Received invalid JSON: %s", msg.data)
                    elif msg.type == aiohttp.WSMsgType.ERROR:
                        _LOGGER.error("WebSocket error: %s", self._ws.exception())
                        break
                    elif msg.type in (
                        aiohttp.WSMsgType.CLOSE,
                        aiohttp.WSMsgType.CLOSING,
                        aiohttp.WSMsgType.CLOSED,
                    ):
                        break

            except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as err:
                _LOGGER.debug(
                    "Connection to %s failed: %s, retrying in %s seconds",
                    self.host,
                    err,
                    RECONNECT_INTERVAL,
                )
            except asyncio.CancelledError:
                raise

            self.available = False
            self._notify_callbacks()

            if self._running:
                await asyncio.sleep(RECONNECT_INTERVAL)

    def _process_message(self, data: dict[str, Any]) -> None:
        """Process an incoming WebSocket message."""
        if "settings" not in data:
            return

        settings = data["settings"]

        if "on" in settings:
            self.on = bool(settings["on"])

        if "current_mode" in settings:
            self.current_mode = int(settings["current_mode"])

        if "list2" in settings:
            self.list2 = settings["list2"]

        if "warning_override" in settings:
            self.warning_override = int(settings["warning_override"])

        if "safe_current_mode" in settings:
            self.safe_current_mode = int(settings["safe_current_mode"])

        if "danger_current_mode" in settings:
            self.danger_current_mode = int(settings["danger_current_mode"])

        if "fw_version" in settings:
            self.fw_version = settings["fw_version"]

        if "img_version" in settings:
            self.img_version = settings["img_version"]

        self._notify_callbacks()

    async def _send_json(self, data: dict[str, Any]) -> None:
        """Send a JSON message over the WebSocket."""
        if self._ws is None or self._ws.closed:
            _LOGGER.warning("WebSocket is not connected, cannot send command")
            return
        async with self._send_lock:
            await self._ws.send_json(data)

    async def turn_on(self) -> None:
        """Turn the light on."""
        await self._send_json(
            {"settings": {"rgb_info_mode": self.current_mode, "on": 1}}
        )

    async def turn_off(self) -> None:
        """Turn the light off."""
        await self._send_json(
            {"settings": {"rgb_info_mode": self.current_mode, "on": 0}}
        )

    async def set_color(self, r: int, g: int, b: int) -> None:
        """Set the RGB color."""
        hex_color = f"#{r:02X}{g:02X}{b:02X}FF"
        await self._send_json(
            {
                "settings": {
                    "rgb_info_mode": self.current_mode,
                    "rgb_rgba": hex_color,
                }
            }
        )

    async def set_brightness(self, brightness: int) -> None:
        """Set brightness (0-100 device scale)."""
        await self._send_json({"settings": {"rgb_info_brightness": brightness}})

    async def set_speed(self, speed: int) -> None:
        """Set effect speed (0-100)."""
        await self._send_json({"settings": {"rgb_info_speed": speed}})

    async def set_effect(self, mode_index: int) -> None:
        """Set the effect mode by index."""
        await self._send_json({"settings": {"rgb_info_mode": mode_index}})

    async def set_warning_override(self, enabled: bool) -> None:
        """Enable or disable warning override."""
        await self._send_json(
            {
                "settings": {
                    "rgb_info_mode": self.current_mode,
                    "warning_override": 1 if enabled else 0,
                }
            }
        )


async def validate_connection(host: str) -> bool:
    """Test if we can connect to the device. Returns True on success."""
    session = aiohttp.ClientSession()
    try:
        ws = await session.ws_connect(f"ws://{host}{WS_PATH}", timeout=5)
        try:
            msg = await ws.receive(timeout=5)
            if msg.type == aiohttp.WSMsgType.TEXT:
                data = json.loads(msg.data)
                return "settings" in data or "wifi" in data or "printer" in data
            return True
        finally:
            await ws.close()
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
        return False
    finally:
        await session.close()
