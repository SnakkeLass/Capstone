# ESP32 Wi-Fi LED Controller

A simple web-based LED controller built with MicroPython for the ESP32 and addressable NeoPixel LED strips. The project hosts a web dashboard directly on the ESP32, allowing users to control LED colors, brightness, power, and lighting effects from any device connected to the same Wi-Fi network.

## Features

- Wi-Fi connectivity
- Browser-based control dashboard
- LED power on/off control
- Custom RGB color selection
- Adjustable brightness (0–100%)
- Multiple lighting effects:
  - Solid Color
  - Rainbow
  - Color Wipe
  - Rainbow Cycle
- Adjustable animation speed
- Lightweight HTTP JSON API
- Dark-themed responsive dashboard

## Hardware Requirements

- ESP32 development board
- WS2812B-compatible addressable LED strip
- External 5V power supply
- Jumper wires
- Wi-Fi network

## Default Configuration

| Setting | Value |
|---|---|
| Microcontroller | ESP32 |
| LED Data Pin | GPIO 14 |
| LED Count | 7 |
| Server Port | 80 |
| Default Color | Red |
| Default Brightness | 100% |
| Default Effect | Solid |

## Wiring

| LED Strip | ESP32 |
|---|---|
| DIN | GPIO 14 |
| GND | GND |
| 5V | External 5V Power Supply |

**Important:** The ESP32 and LED power supply must share a common ground. A logic-level shifter is recommended for reliable data communication.

Do not power large LED strips directly from the ESP32.

## Software Requirements

- MicroPython firmware for ESP32
- Python-compatible MicroPython editor (Thonny recommended)
- Required MicroPython modules:
  - network
  - socket
  - time
  - neopixel
  - machine
  - ujson

## Installation

### 1. Install MicroPython

Flash compatible MicroPython firmware onto your ESP32.

### 2. Configure Wi-Fi

Open the Python script and update the Wi-Fi settings:

```python
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
```

Replace the placeholders with your actual Wi-Fi credentials.

### 3. Configure Your LEDs

Check the LED configuration:

```python
LED_PIN = 14
LED_COUNT = 7
```

Change these values if your wiring or LED count is different.

### 4. Upload the Script

Save the Python script as:

`main.py`

Upload it to the ESP32 filesystem. The script will automatically run when the board starts if saved as `main.py`.

### 5. Open the Dashboard

Open the serial monitor and restart the ESP32.

After connecting to Wi-Fi, the ESP32 will print its IP address:

```text
Connecting to WiFi...
Controller IP: 192.168.x.x
Web server running at http://192.168.x.x
```

Open that IP address in a web browser on a device connected to the same network.

Example:

`http://192.168.1.100`

The LED Controller dashboard should now be available.

## Dashboard Controls

| Control | Function |
|---|---|
| Power | Turns the LED strip on or off |
| Color Picker | Selects a custom RGB color |
| Brightness | Adjusts LED brightness |
| Solid Color | Displays a single color |
| Rainbow | Displays a moving rainbow |
| Color Wipe | Progressively lights up the LED strip |
| Rainbow Cycle | Continuously cycles rainbow colors |
| Animation Speed | Adjusts effect speed |

## HTTP API

The ESP32 runs a lightweight HTTP server on port 80.

The `/api` endpoint accepts POST requests containing JSON data.

### Change LED Color

```json
{
  "color": [0, 255, 0]
}
```

### Change Brightness

```json
{
  "brightness": 50
}
```

### Change Animation Speed

```json
{
  "speed": 75
}
```

### Change Lighting Effect

```json
{
  "effect": "rainbow"
}
```

Supported effects:

- `solid`
- `rainbow`
- `wipe`
- `cycle`

### Turn LEDs Off

```json
{
  "power": false
}
```

API endpoint:

`http://ESP32_IP_ADDRESS/api`

## Troubleshooting

**ESP32 will not connect to Wi-Fi**
- Check your Wi-Fi name and password.
- Make sure the network is available.
- Ensure the ESP32 can connect to a 2.4 GHz network.

**Dashboard will not load**
- Check the ESP32 IP address in the serial monitor.
- Make sure your device is connected to the same local network.
- Verify that the ESP32 server started successfully.

**LEDs do not turn on**
- Check the LED data connection.
- Verify GPIO 14 is connected to DIN.
- Check the external 5V power supply.
- Make sure the ESP32 and LED power supply share a common ground.

**LED colors are incorrect**
- Check LED strip compatibility.
- Verify the color order supported by your LED strip.

## Known Limitations

- Wi-Fi credentials are configured directly in the script.
- Settings reset when the ESP32 restarts.
- Automatic Wi-Fi reconnection is not implemented.
- Dashboard state is not automatically synchronized with the ESP32.
- The HTTP server does not currently include authentication or HTTPS.
- Animation timing may vary depending on network activity.

## Future Improvements

- Automatic Wi-Fi reconnection
- Persistent LED settings
- Additional lighting effects
- Improved animation timing
- Dashboard synchronization
- Better HTTP error handling
- Secure remote access
- Support for multiple LED strips

## License

This project is available for personal use, experimentation, and modification.

A formal open-source license can be added when the project is ready for public distribution.
---

**Built with:** MicroPython, ESP32, HTML, CSS, and JavaScript.
