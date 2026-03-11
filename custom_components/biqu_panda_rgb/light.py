"""Light platform for the Biqu Panda RGB Controller."""

from __future__ import annotations

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import PandaRgbClient
from .const import CONF_HOST, DOMAIN, EFFECTS_LIST


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the light platform."""
    client: PandaRgbClient = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PandaRgbLight(client, entry)])


class PandaRgbLight(LightEntity):
    """Representation of the Panda RGB Controller light."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = EFFECTS_LIST

    def __init__(self, client: PandaRgbClient, entry: ConfigEntry) -> None:
        """Initialize the light."""
        self._client = client
        self._attr_unique_id = f"biqu_panda_rgb_{entry.data[CONF_HOST]}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data[CONF_HOST])},
            manufacturer="Bigtreetech",
            model="Biqu Panda RGB Controller",
            name="Panda RGB Controller",
            sw_version=client.fw_version,
        )

    @property
    def available(self) -> bool:
        """Return if the entity is available."""
        return self._client.available

    @property
    def is_on(self) -> bool:
        """Return true if light is on."""
        return self._client.on

    @property
    def brightness(self) -> int | None:
        """Return the brightness (0-255)."""
        mode_data = self._get_current_mode_data()
        if mode_data is None:
            return None
        device_brightness = mode_data.get("brightness", 50)
        return int(device_brightness * 255 / 100)

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        """Return the RGB color."""
        mode_data = self._get_current_mode_data()
        if mode_data is None:
            return None
        rgba = mode_data.get("rgb_rgba", "#FFFFFFFF")
        return self._parse_rgba(rgba)

    @property
    def effect(self) -> str | None:
        """Return the current effect."""
        mode = self._client.current_mode
        if 0 <= mode < len(EFFECTS_LIST):
            return EFFECTS_LIST[mode]
        return None

    def _get_current_mode_data(self) -> dict | None:
        """Get the data for the current mode from list2."""
        mode = self._client.current_mode
        if self._client.list2 and 0 <= mode < len(self._client.list2):
            return self._client.list2[mode]
        return None

    @staticmethod
    def _parse_rgba(rgba: str) -> tuple[int, int, int]:
        """Parse a #RRGGBBAA hex string to (R, G, B)."""
        rgba = rgba.lstrip("#")
        r = int(rgba[0:2], 16)
        g = int(rgba[2:4], 16)
        b = int(rgba[4:6], 16)
        return (r, g, b)

    async def async_turn_on(self, **kwargs) -> None:
        """Turn the light on."""
        if ATTR_EFFECT in kwargs:
            effect = kwargs[ATTR_EFFECT]
            if effect in EFFECTS_LIST:
                await self._client.set_effect(EFFECTS_LIST.index(effect))

        if ATTR_RGB_COLOR in kwargs:
            r, g, b = kwargs[ATTR_RGB_COLOR]
            await self._client.set_color(r, g, b)

        if ATTR_BRIGHTNESS in kwargs:
            ha_brightness = kwargs[ATTR_BRIGHTNESS]
            device_brightness = int(ha_brightness * 100 / 255)
            device_brightness = max(1, min(100, device_brightness))
            await self._client.set_brightness(device_brightness)

        if not kwargs or (
            ATTR_EFFECT not in kwargs
            and ATTR_RGB_COLOR not in kwargs
            and ATTR_BRIGHTNESS not in kwargs
        ):
            await self._client.turn_on()

    async def async_turn_off(self, **kwargs) -> None:
        """Turn the light off."""
        await self._client.turn_off()

    async def async_added_to_hass(self) -> None:
        """Register callbacks when added to hass."""
        self._client.register_callback(self._handle_update)

    async def async_will_remove_from_hass(self) -> None:
        """Remove callbacks when removed from hass."""
        self._client.remove_callback(self._handle_update)

    @callback
    def _handle_update(self) -> None:
        """Handle state updates from the device."""
        if self._client.fw_version and self._attr_device_info:
            self._attr_device_info = DeviceInfo(
                identifiers=self._attr_device_info["identifiers"],
                manufacturer="Bigtreetech",
                model="Biqu Panda RGB Controller",
                name="Panda RGB Controller",
                sw_version=self._client.fw_version,
            )
        self.async_write_ha_state()
