# Biqu Panda RGB Controller for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/alexdetsch/biqu-pandargbcontroller)](https://github.com/alexdetsch/biqu-pandargbcontroller/releases)
[![License](https://img.shields.io/github/license/alexdetsch/biqu-pandargbcontroller)](LICENSE)

A Home Assistant custom integration for the **Bigtreetech Biqu Panda RGB Controller**, enabling full control of your 3D printer's RGB lighting directly from Home Assistant.

The integration communicates with the controller over its local WebSocket API — no cloud required.

## Features

- **On/Off** control
- **RGB color** picker
- **Brightness** control (0–100%)
- **Light effects** — Static, Breathing, Strobing, Color Cycle, Warning Hot, H2D
- **Real-time state updates** via persistent WebSocket connection
- **Auto-reconnection** if the device becomes temporarily unavailable

## Installation

### HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=alexdetsch&repository=biqu-pandargbcontroller&category=integration)

Or manually:

1. Open **HACS** in Home Assistant
2. Click the **three dots** menu (top right) → **Custom repositories**
3. Add this repository URL and select **Integration** as the category
4. Click **Add**
5. Search for **Biqu Panda RGB Controller** in HACS and install it
6. **Restart Home Assistant**

### Manual Installation

1. Download the [latest release](https://github.com/alexdetsch/biqu-pandargbcontroller/releases)
2. Copy the `custom_components/biqu_panda_rgb/` folder into your Home Assistant `config/custom_components/` directory
3. Restart Home Assistant

## Setup

1. Go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for **Biqu Panda RGB Controller**
4. Enter the **IP address** of your Panda RGB Controller
5. Done! The light entity will appear automatically

> **Tip:** Assign a static IP / DHCP reservation to your Panda RGB Controller so the address doesn't change.

## Usage

Once configured, a `light` entity is created:

| Feature | How to use |
|---|---|
| On/Off | Toggle the light entity |
| Color | Use the RGB color picker |
| Brightness | Use the brightness slider |
| Effect | Select from the effect dropdown |

### Available Effects

| Effect | Description |
|---|---|
| Static | Solid color |
| Breathing | Gentle pulse/fade |
| Strobing | Fast on/off flash |
| Color Cycle | Cycles through colors automatically |
| Warning Hot | Temperature warning indicator |
| H2D | Head-to-Display style lighting |

### Automations

You can use this entity in any Home Assistant automation. Examples:

**Turn red when printing starts:**
```yaml
automation:
  - alias: "Printer started - Red light"
    trigger:
      - platform: state
        entity_id: sensor.my_printer_status
        to: "printing"
    action:
      - service: light.turn_on
        target:
          entity_id: light.panda_rgb_controller
        data:
          rgb_color: [255, 0, 0]
          brightness: 200
```

**Breathing green when print completes:**
```yaml
automation:
  - alias: "Print complete - Green breathing"
    trigger:
      - platform: state
        entity_id: sensor.my_printer_status
        to: "complete"
    action:
      - service: light.turn_on
        target:
          entity_id: light.panda_rgb_controller
        data:
          rgb_color: [0, 255, 0]
          effect: "Breathing"
```

## Network Requirements

- Home Assistant and the Panda RGB Controller must be on the **same local network**
- The integration uses **WebSocket** on port **80** (the same port as the device's web interface)
- No internet/cloud access is needed

## Troubleshooting

| Problem | Solution |
|---|---|
| Device shows as unavailable | Check that the controller is powered on and reachable (try opening its web UI in a browser) |
| Cannot connect during setup | Verify the IP address is correct and that HA can reach the device on port 80 |
| State not updating | The integration auto-reconnects; wait ~10 seconds or reload the integration |

## Development

The integration was built by reverse-engineering the Panda RGB Controller's web frontend, which uses a WebSocket connection at `ws://<host>/ws` with JSON messages.

### Protocol Reference

```
# Turn on
{"settings": {"rgb_info_mode": 0, "on": 1}}

# Set color (RGBA hex, alpha always FF)
{"settings": {"rgb_info_mode": 0, "rgb_rgba": "#FF0000FF"}}

# Set brightness (0-100)
{"settings": {"rgb_info_brightness": 75}}

# Set effect speed (0-100)
{"settings": {"rgb_info_speed": 50}}

# Change effect mode (0=Static, 1=Breathing, 2=Strobing, 3=Color Cycle, 4=Warning Hot, 5=H2D)
{"settings": {"rgb_info_mode": 1}}
```

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

## Acknowledgments

- [Bigtreetech](https://biqu.equipment/) for the Biqu Panda RGB Controller
- [Home Assistant](https://www.home-assistant.io/) community
