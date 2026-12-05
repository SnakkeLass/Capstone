
import network
import socket
import time
import neopixel
import machine
import ujson
import os

# ==========================================================
# ESP32 LED CONTROLLER
# ==========================================================
# Features:
# - Creates its own Wi-Fi Access Point
# - Hosts a web-based LED controller
# - Controls WS2812B / NeoPixel LEDs
# - Supports multiple LED effects
# - Saves system events to a log file
# - Uses buffered logging to reduce flash writes
# ==========================================================


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

WIFI_SSID = "LED_Controller"
WIFI_PASSWORD = "12345678"

LED_PIN = 13
LED_COUNT = 50

LOG_FILE = "led_controller.log"
OLD_LOG_FILE = "led_controller.old"

# Maximum size of the current log file (16 KB)
MAX_LOG_SIZE = 16384

# Write log buffer after 5 messages or 10 seconds
LOG_BUFFER_LIMIT = 5
LOG_FLUSH_INTERVAL = 10000


# ==========================================================
# 2. LOGGING SYSTEM
# ==========================================================
# Logs events to a file in ESP32 flash storage.
#
# Logging is buffered to reduce flash memory writes.
# Old logs are rotated when the current log gets too large.
#
# Log timestamps are elapsed seconds since startup.
# ==========================================================

log_buffer = []

last_log_flush = time.ticks_ms()


def log(message):

    global log_buffer

    # Add uptime to every log entry
    uptime = time.ticks_ms() // 1000

    entry = "[{:06d}] {}\n".format(
        uptime,
        message
    )

    # Print events to the serial terminal
    print(entry.strip())

    # Store the event in RAM until the next flush
    log_buffer.append(entry)

    # Flush when the buffer reaches its limit
    if len(log_buffer) >= LOG_BUFFER_LIMIT:
        flush_log()


def flush_log():

    global log_buffer
    global last_log_flush

    if not log_buffer:
        return

    try:

        # Check the current log file size
        try:
            size = os.stat(LOG_FILE)[6]
        except OSError:
            size = 0

        # Rotate logs if the file exceeds the size limit
        if size >= MAX_LOG_SIZE:

            try:
                os.remove(OLD_LOG_FILE)
            except OSError:
                pass

            try:
                os.rename(LOG_FILE, OLD_LOG_FILE)
                print("Log rotated")
            except OSError:
                pass

        # Append buffered messages to the log file
        with open(LOG_FILE, "a") as f:

            f.write("".join(log_buffer))
            f.flush()

        # Clear the buffer after a successful write
        log_buffer = []

        last_log_flush = time.ticks_ms()

    except Exception as e:

        # Never allow a logging failure to crash the controller
        print("LOGGING ERROR:", e)


def log_periodic_flush():

    # Flush remaining log messages periodically
    if time.ticks_diff(
        time.ticks_ms(),
        last_log_flush
    ) >= LOG_FLUSH_INTERVAL:

        flush_log()


# ==========================================================
# 3. LED INITIALIZATION
# ==========================================================

np = neopixel.NeoPixel(
    machine.Pin(LED_PIN),
    LED_COUNT
)

# Default LED settings
state = {
    "power": True,
    "color": [255, 0, 0],
    "brightness": 100,
    "effect": "solid",
    "speed": 50
}

last_update = time.ticks_ms()
position = 0

log("SYSTEM: Controller started")
log("SYSTEM: LED strip initialized")
log("SYSTEM: LED count = {}".format(LED_COUNT))


# ==========================================================
# 4. WIFI ACCESS POINT
# ==========================================================
# ESP32 creates its own wireless network.
# No router or internet connection is required.
# ==========================================================

wifi = network.WLAN(network.AP_IF)

wifi.active(True)

wifi.config(
    essid=WIFI_SSID,
    password=WIFI_PASSWORD,
    authmode=network.AUTH_WPA_WPA2_PSK
)

# Allow the wireless network to initialize
time.sleep(2)

ip = wifi.ifconfig()[0]

log("WIFI: Access Point started")
log("WIFI: SSID = {}".format(WIFI_SSID))
log("WIFI: IP = {}".format(ip))

print("")
print("================================")
print("     LED CONTROLLER ONLINE")
print("================================")
print("WiFi:     ", WIFI_SSID)
print("Password: ", WIFI_PASSWORD)
print("Address:  ", "http://" + ip)
print("Log file: ", LOG_FILE)
print("================================")
print("")


# ==========================================================
# 5. LED FUNCTIONS
# ==========================================================

def scale_color(color):

    # Apply brightness percentage to RGB values
    brightness = state["brightness"] / 100

    return tuple(
        int(c * brightness)
        for c in color
    )


def clear():

    # Turn off every LED
    for i in range(LED_COUNT):
        np[i] = (0, 0, 0)

    np.write()


def solid():

    # Display one solid color across the entire strip
    color = scale_color(state["color"])

    for i in range(LED_COUNT):
        np[i] = color

    np.write()


def wheel(pos):

    # Convert a position from 0-255 into an RGB rainbow color

    if pos < 85:

        return (
            255 - pos * 3,
            pos * 3,
            0
        )

    elif pos < 170:

        pos -= 85

        return (
            0,
            255 - pos * 3,
            pos * 3
        )

    else:

        pos -= 170

        return (
            pos * 3,
            0,
            255 - pos * 3
        )


def rainbow():

    global position

    # Display a moving rainbow across the strip
    for i in range(LED_COUNT):

        color = wheel(
            (i * 256 // LED_COUNT + position) & 255
        )

        np[i] = scale_color(color)

    np.write()

    position = (position + 1) % 256


def color_wipe():

    global position

    # Fill LEDs one at a time using the selected color
    color = scale_color(state["color"])

    for i in range(LED_COUNT):

        np[i] = (
            color if i <= position
            else (0, 0, 0)
        )

    np.write()

    position = (position + 1) % LED_COUNT


def rainbow_cycle():

    global position

    # Move the rainbow pattern across the strip
    for i in range(LED_COUNT):

        color = wheel(
            (i * 256 // LED_COUNT + position) & 255
        )

        np[i] = scale_color(color)

    np.write()

    position = (position + 2) % 256


# ==========================================================
# 6. LED UPDATE ENGINE
# ==========================================================
# Runs continuously without blocking the web server.
# ==========================================================

def update_leds():

    global last_update

    # Turn off the strip when power is disabled
    if not state["power"]:

        clear()
        return

    effect = state["effect"]

    # Solid color does not require animation timing
    if effect == "solid":

        solid()
        return

    # Higher speed = shorter animation delay
    delay = 110 - state["speed"]

    now = time.ticks_ms()

    if time.ticks_diff(
        now,
        last_update
    ) < delay:

        return

    last_update = now

    # Run the selected animation
    if effect == "rainbow":

        rainbow()

    elif effect == "wipe":

        color_wipe()

    elif effect == "cycle":

        rainbow_cycle()

    else:

        solid()


# ==========================================================
# 7. WEB DASHBOARD
# ==========================================================

HTML = """<!DOCTYPE html>
<html>
<head>

<meta name="viewport" content="width=device-width,initial-scale=1">

<title>LED Controller</title>

<style>

* {
    box-sizing: border-box;
}

body {
    background: #111318;
    color: white;
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 20px;
}

.container {
    max-width: 500px;
    margin: auto;
}

h1 {
    font-size: 26px;
}

.card {
    background: #20232b;
    padding: 20px;
    border-radius: 15px;
    margin-bottom: 15px;
}

label {
    display: block;
    margin: 15px 0 8px;
    color: #bbb;
}

input, select, button {
    width: 100%;
    padding: 12px;
    border-radius: 9px;
    border: none;
    font-size: 16px;
}

input[type=color] {
    height: 60px;
    background: #30343e;
}

input[type=range] {
    accent-color: #8b5cf6;
}

button {
    background: #8b5cf6;
    color: white;
    font-weight: bold;
    margin-top: 10px;
    cursor: pointer;
}

.off {
    background: #454955;
}

select {
    background: #30343e;
    color: white;
}

.status {
    color: #aaa;
    font-size: 13px;
    margin-top: 15px;
}

</style>

</head>

<body>

<div class="container">

<h1>✨ LED Controller</h1>

<div class="card">

    <h3>Power</h3>

    <button onclick="powerToggle()" id="power">
        Turn OFF
    </button>

</div>

<div class="card">

    <h3>Color</h3>

    <input type="color" id="color"
        value="#ff0000"
        onchange="sendColor()">

    <label>Brightness</label>

    <input type="range" id="brightness"
        min="0" max="100" value="100"
        oninput="updateLabel('brightness')"
        onchange="send('brightness',this.value)">

    <span id="brightnessValue">100%</span>

</div>

<div class="card">

    <h3>Effects</h3>

    <select id="effect" onchange="send('effect',this.value)">

        <option value="solid">Solid Color</option>
        <option value="rainbow">Rainbow</option>
        <option value="wipe">Color Wipe</option>
        <option value="cycle">Rainbow Cycle</option>

    </select>

    <label>Animation Speed</label>

    <input type="range" id="speed"
        min="1" max="100" value="50"
        oninput="updateLabel('speed')"
        onchange="send('speed',this.value)">

    <span id="speedValue">50</span>

</div>

<div class="status" id="status">
    Connected to ESP32
</div>

</div>

<script>

async function send(key, value) {

    try {

        let r = await fetch('/api', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                [key]: value
            })
        });

        document.getElementById('status').innerText =
            r.ok ? 'Connected to ESP32' : 'Controller error';

    } catch(e) {

        document.getElementById('status').innerText =
            'Connection lost';

    }

}

function sendColor() {

    let hex = document.getElementById('color').value;

    let rgb = [
        parseInt(hex.substr(1, 2), 16),
        parseInt(hex.substr(3, 2), 16),
        parseInt(hex.substr(5, 2), 16)
    ];

    send('color', rgb);

}

function updateLabel(id) {

    document.getElementById(id + 'Value').innerText =
        document.getElementById(id).value +
        (id === 'brightness' ? '%' : '');

}

function powerToggle() {

    let b = document.getElementById('power');

    let on = b.innerText === 'Turn OFF';

    send('power', !on);

    b.innerText = on ? 'Turn ON' : 'Turn OFF';

    b.className = on ? 'off' : '';

}

</script>

</body>
</html>
"""


# ==========================================================
# 8. API HANDLER
# ==========================================================
# Receives commands from the browser.
# Only records changes when a setting actually changes.
# ==========================================================

def handle_api(data):

    global position

    # ----------------------------------
    # POWER CONTROL
    # ----------------------------------

    if "power" in data:

        new_power = bool(data["power"])

        if new_power != state["power"]:

            state["power"] = new_power

            log(
                "API: Power turned {}".format(
                    "ON" if new_power else "OFF"
                )
            )

    # ----------------------------------
    # COLOR CONTROL
    # ----------------------------------

    if "color" in data:

        color = data["color"]

        if (
            isinstance(color, list)
            and len(color) == 3
            and all(
                isinstance(x, int) and 0 <= x <= 255
                for x in color
            )
        ):

            if color != state["color"]:

                state["color"] = color

                log(
                    "API: Color changed to {}".format(color)
                )

    # ----------------------------------
    # BRIGHTNESS CONTROL
    # ----------------------------------

    if "brightness" in data:

        new_brightness = max(
            0,
            min(100, int(data["brightness"]))
        )

        if new_brightness != state["brightness"]:

            state["brightness"] = new_brightness

            log(
                "API: Brightness changed to {}%".format(
                    new_brightness
                )
            )

    # ----------------------------------
    # ANIMATION SPEED
    # ----------------------------------

    if "speed" in data:

        new_speed = max(
            1,
            min(100, int(data["speed"]))
        )

        if new_speed != state["speed"]:

            state["speed"] = new_speed

            log(
                "API: Animation speed changed to {}".format(
                    new_speed
                )
            )

    # ----------------------------------
    # EFFECT SELECTION
    # ----------------------------------

    if "effect" in data:

        new_effect = data["effect"]

        if new_effect in (
            "solid",
            "rainbow",
            "wipe",
            "cycle"
        ):

            if new_effect != state["effect"]:

                state["effect"] = new_effect

                position = 0

                log(
                    "API: Effect changed to {}".format(
                        new_effect
                    )
                )


# ==========================================================
# 9. HTTP RESPONSE FUNCTION
# ==========================================================

def response(
    client,
    content,
    content_type="text/html",
    status="200 OK"
):

    # Send an HTTP response with the appropriate headers
    encoded = content.encode()

    header = (
        "HTTP/1.1 " + status + "\r\n"
        "Content-Type: " + content_type + "; charset=utf-8\r\n"
        "Content-Length: " + str(len(encoded)) + "\r\n"
        "Connection: close\r\n"
        "Access-Control-Allow-Origin: *\r\n"
        "\r\n"
    )

    client.send(header.encode())
    client.send(encoded)


# ==========================================================
# 10. HTTP SERVER INITIALIZATION
# ==========================================================

server = socket.socket()

server.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

server.bind(("0.0.0.0", 80))

server.listen(2)

# Short timeout allows the LED engine to keep running
server.settimeout(0.05)

log("HTTP: Web server started on port 80")
log("SYSTEM: Controller ready")

print("Web server running at http://" + ip)


# ==========================================================
# 11. MAIN LOOP
# ==========================================================
# This loop:
# - Updates the LEDs
# - Accepts browser connections
# - Handles dashboard requests
# - Processes API commands
# - Flushes the logging buffer periodically
# ==========================================================

while True:

    # Update LED animations
    update_leds()

    # Flush pending log messages periodically
    log_periodic_flush()

    try:

        # Wait for a browser connection
        client, address = server.accept()

        try:

            client.settimeout(1)

            # Read the HTTP request line
            request = client.readline().decode().strip()

            parts = request.split(" ")

            if len(parts) < 2:

                log("HTTP ERROR: Invalid request")

                client.close()
                continue

            method = parts[0]
            path = parts[1]

            content_length = 0

            # Read HTTP headers
            while True:

                line = client.readline()

                if not line or line == b"\r\n":
                    break

                if line.lower().startswith(b"content-length:"):

                    content_length = int(
                        line.split(b":", 1)[1].strip()
                    )

            # Read the request body
            body = b""

            while len(body) < content_length:

                chunk = client.recv(
                    content_length - len(body)
                )

                if not chunk:
                    break

                body += chunk

            # ----------------------------------
            # DASHBOARD REQUEST
            # ----------------------------------

            if path == "/" and method == "GET":

                log("HTTP: Dashboard requested")

                response(client, HTML)

            # ----------------------------------
            # API REQUEST
            # ----------------------------------

            elif path == "/api" and method == "POST":

                try:

                    data = ujson.loads(body)

                    handle_api(data)

                    response(
                        client,
                        ujson.dumps({
                            "success": True
                        }),
                        "application/json"
                    )

                except Exception as e:

                    log("API ERROR: {}".format(e))

                    response(
                        client,
                        ujson.dumps({
                            "success": False
                        }),
                        "application/json",
                        "400 Bad Request"
                    )

            # ----------------------------------
            # UNKNOWN REQUEST
            # ----------------------------------

            else:

                log(
                    "HTTP: 404 {} {}".format(
                        method,
                        path
                    )
                )

                response(
                    client,
                    "Not Found",
                    "text/plain",
                    "404 Not Found"
                )

        finally:

            # Always close the browser connection
            client.close()

    except OSError:
        # Normal socket timeout; continue the main loop
        pass

    except Exception as e:

        # Record unexpected server errors
        log("SERVER ERROR: {}".format(e))

    # Periodically save pending logs
    log_periodic_flush()
