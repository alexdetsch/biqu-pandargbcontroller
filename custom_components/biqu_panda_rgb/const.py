"""Constants for the Biqu Panda RGB Controller integration."""

DOMAIN = "biqu_panda_rgb"
CONF_HOST = "host"
DEFAULT_PORT = 80
WS_PATH = "/ws"
RECONNECT_INTERVAL = 10

EFFECTS_LIST = [
    "Static",
    "Breathing",
    "Strobing",
    "Color Cycle",
    "Warning Hot",
    "H2D",
]

# Mapping from display name to protocol value
EFFECTS_PROTOCOL = [
    "Static",
    "Breathing",
    "Strobing",
    "Color_Cycle",
    "Warning_Hot",
    "H2D",
]
