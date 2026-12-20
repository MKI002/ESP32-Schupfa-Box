# Setup guide

[← back to the overview](../README.md)

From a bag of parts to live values in Home Assistant. Commands are shown for Windows
(as used for this build) with the Linux / macOS form next to them where it differs.

1. [Wire the display](#1-wire-the-display)
2. [Install the tools](#2-install-the-tools)
3. [Find the inverter's Bluetooth address](#3-find-the-inverters-bluetooth-address)
4. [Configure](#4-configure)
5. [Flash over USB](#5-flash-over-usb)
6. [Connect to Wi-Fi](#6-connect-to-wi-fi)
7. [Add to Home Assistant](#7-add-to-home-assistant)
8. [Put it next to the inverter](#8-put-it-next-to-the-inverter)
9. [Optional: PVOutput](#9-optional-pvoutput)
10. [Updates over the air](#10-updates-over-the-air)
11. [Troubleshooting](#troubleshooting)

## 1. Wire the display

Unplug USB while wiring. Four female-to-female jumper wires, no soldering.

![Wiring diagram](images/wiring.png)

VCC goes to 3V3, never to 5V. Go by the labels printed next to the pins. Clone boards print them as `22`, `G22`, `IO22` or `D22`,
and some OLED modules swap GND and VCC.

For the external antenna, click the small U.FL (IPEX) end of the pigtail onto the socket on the
ESP32 module and screw the antenna onto the SMA end. Never run the board without an antenna attached.

## 2. Install the tools

You need Python 3 and ESPHome (built with ESPHome 2026.11.3, Python 3.13).

```powershell
py -m pip install --user esphome        # Windows
```
```bash
pip3 install esphome                    # Linux / macOS
```

**Windows only:** boards with a CP2102 chip need the
[CP210x USB to UART driver](https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers)
from Silicon Labs. Without it no COM port appears. Windows Update often offers it under
*Settings > Windows Update > Advanced options > Optional updates > Driver updates*.

**Windows only:** keep the project in a path **without spaces** (for example `C:\esphome\schupfa-box`).
The ESP-IDF build fails with a missing `sections.ld` otherwise.

## 3. Find the inverter's Bluetooth address

You need the Bluetooth MAC address of the inverter. It starts with `00:80:25`. Ways to find it:

- **An existing logger app** often shows it on its main or device screen. This is how it was
  found for this build.
- **SMA Sunny Explorer** on a Windows PC with Bluetooth lists it in the device details.
- **A phone scan** with an app that shows addresses of Classic Bluetooth devices, for example
  "Serial Bluetooth Terminal" on Android: *Devices > Bluetooth Classic > Scan*. The inverter
  shows up as `SMA...` followed by its serial number.

Scanning only works **in daylight**, and only while no other device is connected to the inverter.

The inverter also has a user password. The SMA default is `0000`.

## 4. Configure

```bash
cd firmware
cp secrets.example.yaml secrets.yaml      # Windows: copy secrets.example.yaml secrets.yaml
```

Edit `secrets.yaml`:

| Key | Value |
| --- | --- |
| `ota_password` | any password, protects over-the-air updates |
| `sma_mac` | the address from step 3 |
| `sma_password` | inverter user password, default `0000` |
| `pvoutput_api_key`, `pvoutput_system_id` | optional, see step 9. Leave empty to disable |

Wi-Fi credentials are **not** entered here, see step 6.

Options at the top of `schupfa-box.yaml`:

| Substitution | Meaning |
| --- | --- |
| `language` | `"en"` or `"de"`, switches every text on the display including the setup screen. Entity names and IDs in Home Assistant stay English |
| `name`, `friendly_name` | host name in the network (`esp32-schupfa-box`) and display name in Home Assistant (`ESP32 Schupfa Box`). Home Assistant builds the entity IDs from the display name: `sensor.esp32_schupfa_box_power` and so on |
| `timezone` | for the clock and the PVOutput timestamps |
| `wake_watts`, `idle_watts`, `idle_minutes` | when the display wakes and sleeps: watts above the night level that count as the first watts of the day (10), watts below which the box watches for the end of the day (60), minutes the power has to stay low and flat before it says good night (20) |
| `page_seconds` | how long each display page stays before the next one slides in (30) |
| `demo_page_seconds` | the same while "Display demo" is on (5); the morning greeting and the fireworks still play to their end |
| `setup_ssid` | name of the setup hotspot |
| `touch_pin` | pin for the optional touch wake |

The language can also be chosen on the command line without editing the file:

```bash
esphome -s language de run schupfa-box.yaml
```

## 5. Flash over USB

Connect the board with a USB **data** cable and find its serial port
(Windows: Device Manager > Ports, for example `COM3`; Linux: `/dev/ttyUSB0`).

```powershell
py -m esphome run schupfa-box.yaml --device COM3
```
```bash
esphome run schupfa-box.yaml --device /dev/ttyUSB0
```

The first build downloads the toolchain and takes several minutes.

Many DevKitC clones do not enter flash mode on their own. When the console shows
`Connecting...`: **hold BOOT, tap EN, keep holding BOOT for about 3 seconds, release.**

After flashing the display shows the setup screen.

## 6. Connect to Wi-Fi

The box opens an open hotspot called **"Schupfa-Box Setup"** as long as it has no Wi-Fi.
There is deliberately no hotspot password: reading a random password off a 0.96" display
(0 or O? l or I?) is no fun.

<p>
  <img src="images/display/setup-wifi-en.png" width="262" alt="Setup screen in English">
  <img src="images/display/setup-wifi-de.png" width="262" alt="Setup screen in German">
</p>

- **With a phone:** join "Schupfa-Box Setup". The setup page opens by itself, otherwise browse
  to `192.168.4.1`. Pick your 2.4 GHz network and enter its password.
- **Over USB:** open [web.esphome.io](https://web.esphome.io) in Chrome or Edge, click *Connect*,
  choose the serial port, then *Configure Wi-Fi*. Do not click *Install* there.

The box remembers the network. The hotspot only comes back if that network is unreachable
for a minute.

## 7. Add to Home Assistant

Home Assistant discovers the box on its own: *Settings > Devices & services*, the new ESPHome
device appears under *Discovered*, click *Configure*. Home Assistant sets the API encryption key
during this step, there is no key to copy around.

If it is not discovered, add the *ESPHome* integration manually with the IP address shown on
the system page of the display.

## 8. Put it next to the inverter

1. **Switch off every other Bluetooth client of the inverter** (old logger phone, Sunny Explorer).
   The inverter talks to one device only.
2. Power the box from any 5 V USB supply within Bluetooth range of the inverter. It also needs
   Wi-Fi there.
3. In daylight the display changes from "Searching" to the live page within a minute or two,
   and the Bluetooth sensor in Home Assistant changes to `Connected`.

<p>
  <img src="images/display/anim-searching-sma.gif" width="262" alt="Searching page">
  <img src="images/display/anim-live.gif" width="262" alt="Live page">
</p>

## 9. Optional: PVOutput

Enter the API key and system ID from your PVOutput account settings in `secrets.yaml` and flash again.
The key must have write access. Check the sensor "PVOutput last upload" in daylight.
If a phone app uploaded to the same system before, the history simply continues.

## 10. Updates over the air

After the first USB flash the cable is no longer needed:

```powershell
py -m esphome run schupfa-box.yaml        # no --device: finds the box in the network
```

Build without flashing:

```bash
esphome compile schupfa-box.yaml
esphome -s language de compile schupfa-box.yaml
```

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| No COM port appears | Missing CP210x driver (Windows), or a charge-only USB cable. Try another cable first |
| Flashing hangs at `Connecting...` | Hold BOOT, tap EN, keep BOOT held for a few seconds |
| Build fails with a missing `sections.ld` (Windows) | The project path contains a space. Move it, or set `esphome: build_path:` to a path without spaces |
| Display stays black | Wrong wiring (VCC on 3V3?), or the module uses I2C address `0x3D`: change `address` in the display section. After "good night" the display sleeps until the first watts of the next day: switch on "Display demo" to see it |
| Hotspot "Schupfa-Box Setup" is not visible | The box is already in a Wi-Fi. It only opens the hotspot when it has none |
| Stuck on "Searching" in daylight | Another device is connected to the inverter, the box is out of range, the MAC address is wrong, or the inverter password is not `0000` |
| "Searching" around dusk and dawn | Normal. The inverter is powered by the PV modules and its Bluetooth goes off when the light does |
| "PVOutput upload" shows Problem | Read-only API key, wrong system ID, or no internet. It retries every 5 minutes |
| Box goes offline at night on a power bank | At night it draws only about 50 mA, and many power banks switch off below that. Use a USB wall charger |
| Touch wake reacts badly | The threshold in the touch section is a starting value and has to be calibrated for your wire and screw |
