# Schupfa Box

A tiny ESP32 + OLED box that reads an old **SMA solar inverter over Bluetooth** and feeds
**Home Assistant**, with an optional direct upload to **PVOutput.org**.
ESPHome firmware, animated display, 3D-printed wall case.

![Schupfa Box on the wall](docs/render-hero.jpg)

Older SMA inverters (Sunny Boy / Sunny Tripower from around 2010 - 2014) have no LAN or Wi-Fi,
only SMA's own Bluetooth protocol. The usual workaround is an old Android phone running a logger
app next to the inverter, which is exactly what this box replaces. "Schupfa" is the nickname of
the PV system it was built for.

| Live | History | System |
| --- | --- | --- |
| ![Live page](docs/display/anim-live.gif) | ![History page](docs/display/anim-history.gif) | ![System page](docs/display/anim-system.gif) |
| **Searching** | **Night** | **Page rotation** |
| ![Searching for the inverter](docs/display/anim-searching-sma.gif) | ![Night page](docs/display/anim-night.gif) | ![Page rotation](docs/display/anim-page-rotation.gif) |

## Features

- Reads power, energy today / total, per-phase and per-string values from the inverter via
  Classic Bluetooth (ESPHome external component
  [esphome_smabluetooth](https://github.com/keerekeerweere/esphome_smabluetooth)).
- Native Home Assistant integration (ESPHome API), over-the-air updates.
- Optional direct upload to PVOutput.org every 5 minutes. It runs on the ESP32 itself,
  so it keeps working while Home Assistant is down.
- 0.96" OLED with three rotating, animated pages: live power, 6-hour history graph, system status.
- Display texts in **English or German** (one line in the config).
- First-time Wi-Fi setup without typing any password from a tiny screen: open setup hotspot
  with captive portal, or over USB with [web.esphome.io](https://web.esphome.io).
- OLED care: 25 % brightness, display off between sunset and sunrise, optional
  "only on touch" mode using a case screw as touch button.
- Parametric, support-free 3D-printed wall case with an external antenna.

## Project status

| Part | State |
| --- | --- |
| Firmware build, Wi-Fi setup, Home Assistant, display, OTA | working on the real hardware |
| Generic firmware in this repo (`firmware/schupfa-box.yaml`) | builds for English and German |
| Bluetooth link to the inverter (Sunny Tripower TL, 2013) | **not verified yet**, first daylight test pending. The upstream component was tested by its author on an SB3000TL-20 |
| PVOutput upload | implemented, **not verified yet** |
| Case | designed, **not test-printed yet** |

This table is updated as things get tested.

## Hardware

Exactly the parts used for this build:

| Qty | Part | Notes |
| --- | --- | --- |
| 1 | ESP32-WROOM-32U DevKitC V4 clone, USB-C, CP2102 | DUBEUYEW 2-pack incl. IPEX-to-SMA pigtails and 2.4 GHz antennas (Amazon ASIN B0F65G3V81). It must be a **classic ESP32**: the S2 / S3 / C3 / C6 have no Classic Bluetooth and will not work |
| 1 | 0.96" OLED, SSD1306, 128x64, I2C, white, 4-pin header pre-soldered | APKLVSR 3-pack |
| 4 | Dupont jumper wires, female-female | AZDelivery. Both boards have male pins |
| 4 + 4 | M3 x 12 countersunk screws + M3 nuts | case front |
| 4 + 4 | M2 x 8 countersunk screws + M2 nuts | OLED mounting |
| 1 | USB-C data cable and a 5 V USB power supply | a charge-only cable cannot flash |
| ~35 g | PLA filament | printed on a Bambu Lab A1 mini |
| 2 | 3 - 3.5 mm wood screws with wall plugs | wall mounting |

A board with the PCB antenna (WROOM-32 without "U") works too if the Wi-Fi and Bluetooth
signal at the inverter is good; the case then needs no antenna hole.

## Wiring

Four jumper wires, no soldering.

![Wiring](docs/wiring.png)

| OLED | ESP32 |
| --- | --- |
| GND | GND |
| VCC | 3V3 |
| SCL | GPIO22 |
| SDA | GPIO21 |

## Quick start

```bash
pip install esphome
cd firmware
cp secrets.example.yaml secrets.yaml      # then enter the inverter MAC and passwords
esphome run schupfa-box.yaml              # first time over USB, later over the air
```

Then join the open Wi-Fi **"Schupfa-Box Setup"** with a phone, pick your home network,
and add the discovered device in Home Assistant.

The full walk-through with every command, the Windows specifics and the pitfalls is in
**[docs/SETUP.md](docs/SETUP.md)**.

## Display

| Page | Shown when | Content |
| --- | --- | --- |
| Live | inverter connected | power, energy today, power bar |
| Searching | no Bluetooth link yet | Bluetooth symbol with radio waves |
| Night | inverter asleep | moon, energy of the day |
| History | always | power of the last 6 hours |
| System | always | Home Assistant link, IP, Wi-Fi signal, Bluetooth state |

The first page depends on the situation, then history and system follow, 7 seconds each.

![First-time setup screen](docs/display/setup-wifi-en.png)

Switches in Home Assistant:

| Switch | Effect |
| --- | --- |
| Display demo | cycles through all pages with example values, also at night |
| Display night rest | display off from sunset to sunrise (default on) |
| Display only on touch | display stays off and wakes for a minute on touch (needs a wire to GPIO4) |
| Display test frame | 1-pixel border and centre cross, to check the case window alignment |

## Home Assistant entities

- Sensors: Power, Energy today, Energy total, Voltage / Current / Power for L1 - L3,
  PV1 / PV2 voltage / current / power, Wi-Fi signal, PVOutput last upload
- Text sensors: Status, Bluetooth
- Binary sensors: Touch, PVOutput upload failed

## PVOutput

Set `pvoutput_api_key` and `pvoutput_system_id` in `secrets.yaml` to switch the upload on.
Every 5 minutes, and only while the inverter is connected, the box sends energy today, power
and the L1 voltage to PVOutput's `addstatus` service. A failed upload is retried on the next
cycle. The API key needs write access (not the "read only" key).

## Case

![Case opened](docs/render-open.jpg)

36 x 95 x 32 mm, two parts, prints without supports. STL files, print settings, assembly and
the parametric CadQuery source are in **[case/](case/README.md)**.

![Size comparison next to a light switch](docs/render-wall.jpg)

All dimensions at a glance (four views, a section through the middle and an isometric view):

[![Dimensioned drawing](docs/drawing-views.png)](docs/drawing-views.png)

## Good to know

- The inverter serves **one Bluetooth master at a time**. Switch off Sunny Explorer or any
  phone logger app, or the box will search forever.
- The inverter is powered by the PV modules. At night its Bluetooth is off, so "Searching"
  or "Night" after sunset is normal.
- More in the troubleshooting section of the [setup guide](docs/SETUP.md#troubleshooting).

## Credits

- [esphome_smabluetooth](https://github.com/keerekeerweere/esphome_smabluetooth) by keerekeerweere
  does the actual SMA Bluetooth protocol work.
- [ESPHome](https://esphome.io) and [Home Assistant](https://www.home-assistant.io).

## License

[MIT](LICENSE)
