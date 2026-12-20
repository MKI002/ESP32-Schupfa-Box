<p align="center">
  <img src="docs/images/banner.webp" width="100%" alt="Schupfa Box: an ESP32 that puts an old Bluetooth-only SMA solar inverter into Home Assistant and PVOutput">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/ESPHome-2026.11-0b1220?style=flat-square&logo=esphome&logoColor=white" alt="ESPHome 2026.11">
  <img src="https://img.shields.io/badge/Home%20Assistant-native%20API-18bcf2?style=flat-square&logo=homeassistant&logoColor=white" alt="Home Assistant native API">
  <img src="https://img.shields.io/badge/ESP32-WROOM--32U-e7352c?style=flat-square&logo=espressif&logoColor=white" alt="ESP32-WROOM-32U">
  <img src="https://img.shields.io/badge/PVOutput-direct%20upload-f4b740?style=flat-square" alt="PVOutput direct upload">
  <img src="https://img.shields.io/badge/case-3D%20printed-1b4a9c?style=flat-square" alt="3D printed case">
  <img src="https://img.shields.io/badge/license-MIT-3da639?style=flat-square" alt="MIT license">
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="docs/SETUP.md"><b>Setup guide</b></a> ·
  <a href="#hardware"><b>Hardware</b></a> ·
  <a href="#wiring"><b>Wiring</b></a> ·
  <a href="#the-display"><b>Display</b></a> ·
  <a href="#case"><b>Case</b></a>
</p>

## Why this exists

Our PV system, nicknamed *Schupfa* (Bavarian for "shed"), runs on an **SMA Sunny Tripower TL** that was installed in 2013.
Inverters of that generation come from a time before everything had Wi-Fi. Ours has no network
connection at all: the only way to get live data out of it is SMA's own Bluetooth protocol.

So until now an old Android phone sat next to the inverter. A logger app on it read the inverter
over Bluetooth and uploaded the numbers to PVOutput.org. It did the job, but a phone that is more
than ten years old makes a fragile data logger. Every few weeks the app or the phone stopped, and
the history had a hole until somebody noticed.

The Schupfa Box replaces that phone with an ESP32. It speaks **Bluetooth to the inverter** and
**Wi-Fi to everything else**. Home Assistant gets every value natively through ESPHome, and
PVOutput.org gets its upload straight from the box, so the long-term history keeps running even
while Home Assistant is down. A small OLED shows what is going on without opening any app.

<p align="center">
  <img src="docs/images/architecture.svg" width="100%" alt="PV modules feed the SMA inverter. The Schupfa Box reads it over Bluetooth and sends the data over Wi-Fi to Home Assistant and PVOutput.org">
</p>

<table>
  <tr>
    <td width="44%"><img src="docs/images/render-hero.jpg" alt="Schupfa Box mounted on a wall"></td>
    <td>
      <h3>At a glance</h3>
      <ul>
        <li><b>Reads</b> power, energy today and total, every phase and every string, over Classic Bluetooth</li>
        <li><b>Home Assistant</b> through the native ESPHome API, with over-the-air updates</li>
        <li><b>PVOutput.org</b> upload every 5 minutes, directly from the ESP32</li>
        <li><b>Animated OLED</b> with live power, a 6-hour graph and a status page</li>
        <li><b>English or German</b> display texts, one line in the config</li>
        <li><b>Wi-Fi setup without typing</b> a password off a tiny screen</li>
        <li><b>OLED care</b>: dimmed, asleep whenever the modules are, optional touch wake</li>
        <li><b>Wall case</b> that prints without supports, 36 x 95 x 32 mm</li>
      </ul>
      Works with the SMA inverters supported by
      <a href="https://github.com/keerekeerweere/esphome_smabluetooth">esphome_smabluetooth</a>
      (Sunny Boy and Sunny Tripower models with built-in Bluetooth, roughly 2010 to 2014).
    </td>
  </tr>
</table>

## The display

A 0.96" OLED with 128 x 64 pixels. During the day four pages rotate, 30 seconds each, with a
slide between them. The display follows the production day by itself: it wakes with the first
watts in the morning and goes dark when the modules are done in the evening.

<p align="center">
  <img src="docs/images/display/anim-boot.gif" width="262" alt="Boot: a line opens like a CRT, the Home Assistant logo draws itself, the name types in, Wi-Fi, Home Assistant and Bluetooth tick off, then a wipe to the pages">
  <img src="docs/images/display/anim-good-morning.gif" width="262" alt="Good morning: the sun rises, a boot bar fills, then the first watts of the day">
  <img src="docs/images/display/anim-live.gif" width="262" alt="Live page: the sun travelling on its bow through the day, current power and energy today">
</p>
<p align="center">
  <img src="docs/images/display/anim-history.gif" width="262" alt="History page: power graph of the last 6 hours">
  <img src="docs/images/display/anim-system.gif" width="262" alt="System page: small Home Assistant logo with a heartbeat line, Wi-Fi and Bluetooth bars, IP address and uptime">
  <img src="docs/images/display/anim-records.gif" width="262" alt="Records page: today as a ring against the best day, the best day with its energy and date, peak power, then fireworks for a new record">
</p>
<p align="center">
  <img src="docs/images/display/anim-night.gif" width="262" alt="Good night: the moon rises, stars twinkle, a shooting star, z's and a sheep hopping a fence">
  <img src="docs/images/display/anim-searching-sma.gif" width="262" alt="Searching page: the Bluetooth rune pings, then the link is found">
  <img src="docs/images/display/anim-spot-finder.gif" width="262" alt="Spot finder: Wi-Fi and Bluetooth bars across the screen with a goal line">
</p>

| Page | Shown when | Content |
| --- | --- | --- |
| Boot | after power-up, 6 to 20 seconds | the Home Assistant logo draws itself, then Wi-Fi, Home Assistant and Bluetooth tick off as they really connect |
| Good morning | 5 minutes, once a day, when the first watts arrive | sunrise, a short boot bar, then the watts coming in |
| Live | inverter connected | the sun on its bow from the start to the end of the production day, power, energy today |
| History | during the day | power of the last 6 hours |
| System | during the day | a small Home Assistant logo with a heartbeat line (it beats while Home Assistant is connected, a dotted line when not), Wi-Fi and Bluetooth as bars with their values, IP address and uptime taking turns |
| Records | during the day | today as a ring against the best day (it sweeps in and fills, pulses when today is the best), the best day with energy and date, the highest peak power. A new record plays 6 seconds of fireworks |
| Good night | 5 minutes, when production is over, then the display goes dark | the moon rises into a new random sky each time: twinkling stars, shooting stars, drifting z's and now and then a satellite or a sheep hopping a fence; energy of the day |
| Searching | no Bluetooth link | the Bluetooth rune sends out pings with a small satellite circling it, the link state slides in; when the link comes up the rings fall into the rune and a check pops |
| Spot finder | switch "Display spot finder" (turns itself off after 30 minutes) | "WiFi" and "Bluetooth" with their value (dBm, %) and a bar across the whole screen. A goal line with two arrowheads marks "good from here" and pops when the bar crosses it, the zone still to reach is dotted, a dotted mark holds the best value so far. Without a value the bar is empty and says why ("no WiFi", "waiting for SMA", "asleep (night)"). The inverter reports Bluetooth about every 10 seconds while it is on |
| Setup | no Wi-Fi for a minute (the setup hotspot is open) | how to join the hotspot or set up Wi-Fi over USB |

**How it knows.** The box only looks at the inverter, not at the clock or the weather:

- *Morning:* the power rises at least 10 W above the level it had during the night and stays
  there for a minute. The box compares against the night level instead of waiting for "more than
  zero", so a source that keeps repeating a small value through the night does not fool it.
- *Evening:* the power is below 60 W and has not moved for 20 minutes, or the Bluetooth link has
  been gone that long after a low reading. A cloud does not trigger it: under a cloud the power
  stays far above that, or at least keeps moving.
- *The bow on the Live page* spans the production day the box has learned: today's first watts to
  yesterday's end. On the very first day it uses the calculated sunrise and sunset.

- *Records:* a higher peak power counts at once and gets fireworks when it beats the record of an
  earlier day (once a day; a peak creeping up later that day is saved silently). The day's energy
  is only certain when production is over, so the best day and the best day of the month are
  judged at "good night". The month is celebrated from the 8th on, so its first days do not
  count as a record by default, and winter gets its own small party. A record of 0 means
  "unknown": the first value fills it without fireworks. The records live in flash and are only
  written when one falls; starting values can be set with `record_*` at the top of the YAML,
  and the button "Reset records" clears them.
- *Spot finder:* the goal line sits at -67 dBm for Wi-Fi and at 60 % for Bluetooth
  (`spot_wifi_good`, `spot_bt_good`).

The three thresholds are `wake_watts`, `idle_watts` and `idle_minutes` at the top of the YAML.
The logic lives in [`firmware/day_state.h`](firmware/day_state.h) and
[`firmware/day_arc.h`](firmware/day_arc.h), the records in [`firmware/records.h`](firmware/records.h), and is tested on the PC against simulated days
([`firmware/test`](firmware/test)).

Five switches show up in Home Assistant:

| Switch | Effect |
| --- | --- |
| Display demo | cycles through all pages, both greetings and the fireworks with example values, also at night |
| Display night rest | display sleeps from "good night" until the first watts of the next day (on by default). Off: display always on |
| Display only on touch | display stays off and wakes for a minute on touch (needs a wire to GPIO4) |
| Display test frame | 1-pixel border and centre cross, to check the alignment of the case window |
| Display spot finder | shows the spot finder page to find the best place for the box; turns itself off after 30 minutes |

## Hardware

Exactly the parts used for this build. Everything plugs together, nothing is soldered.

<table>
  <tr><th width="150"></th><th width="70">Qty</th><th width="250">Part</th><th>Notes</th></tr>
  <tr><td><img src="docs/images/parts/esp32.png" width="124" alt=""></td><td align="center">1</td><td><b>ESP32-WROOM-32U DevKitC V4</b>, USB-C, CP2102</td><td>DUBEUYEW 2-pack (Amazon ASIN B0F65G3V81). It has to be a <b>classic ESP32</b>: the S2, S3, C3 and C6 have no Classic Bluetooth and will not work</td></tr>
  <tr><td><img src="docs/images/parts/antenna.png" width="124" alt=""></td><td align="center">1</td><td><b>2.4 GHz antenna</b> with U.FL (IPEX) to SMA pigtail</td><td>included with the board above</td></tr>
  <tr><td><img src="docs/images/parts/oled.png" width="124" alt=""></td><td align="center">1</td><td><b>0.96" OLED</b>, SSD1306, 128 x 64, I2C, white</td><td>APKLVSR 3-pack, 4-pin header already soldered. Board 25.6 x 25.9 mm, marked JMD0.96D-1</td></tr>
  <tr><td><img src="docs/images/parts/jumpers.png" width="124" alt=""></td><td align="center">4</td><td><b>Jumper wires</b>, female to female</td><td>AZDelivery. Both boards have male pins</td></tr>
  <tr><td><img src="docs/images/parts/screws-m3.png" width="124" alt=""></td><td align="center">4 + 4</td><td><b>M3 x 8</b> countersunk screws and M3 nuts</td><td>close the case</td></tr>
  <tr><td><img src="docs/images/parts/screws-m2.png" width="124" alt=""></td><td align="center">4 + 4</td><td><b>M2 x 8</b> countersunk screws and M2 nuts</td><td>hold the OLED on the front plate</td></tr>
  <tr><td><img src="docs/images/parts/usb.png" width="124" alt=""></td><td align="center">1</td><td><b>USB-C data cable</b> and a 5 V USB power supply</td><td>a charge-only cable cannot flash</td></tr>
  <tr><td><img src="docs/images/parts/pla.png" width="124" alt=""></td><td align="center">35 g</td><td><b>PLA filament</b></td><td>printed on a Bambu Lab A1 mini</td></tr>
  <tr><td><img src="docs/images/parts/wall-screws.png" width="124" alt=""></td><td align="center">2</td><td><b>Wood screws</b>, 3 to 3.5 mm, with wall plugs</td><td>wall mounting</td></tr>
</table>

A board with the PCB antenna (WROOM-32 without the "U") works too if Wi-Fi and Bluetooth are
strong at the inverter. The case then needs no antenna hole.

## Wiring

<p align="center">
  <img src="docs/images/wiring.png" width="100%" alt="Wiring diagram: OLED GND to ESP32 GND, VCC to 3V3, SCL to GPIO22, SDA to GPIO21">
</p>

## Quick start

```bash
pip install esphome
cd firmware
cp secrets.example.yaml secrets.yaml      # then enter the inverter's Bluetooth address
esphome run schupfa-box.yaml              # first time over USB, later over the air
```

1. Join the open Wi-Fi **"Schupfa-Box Setup"** with a phone and pick your home network.
2. Add the discovered device in Home Assistant.
3. Put the box next to the inverter and switch off every other Bluetooth logger.

<p align="center">
  <img src="docs/images/display/setup-wifi-en.png" width="262" alt="Setup screen in English">
  <img src="docs/images/display/setup-wifi-de.png" width="262" alt="Setup screen in German">
</p>

The full walk-through with every command, the Windows specifics and the pitfalls is in the
**[setup guide](docs/SETUP.md)**.

## Home Assistant

The box shows up as one ESPHome device named *ESP32 Schupfa Box* (`esp32-schupfa-box.local`).
All entity IDs start with `esp32_schupfa_box_`, for example `sensor.esp32_schupfa_box_power`
and `sensor.esp32_schupfa_box_energy_today`.

| Kind | Entities |
| --- | --- |
| Sensors | Power, Energy today, Energy total, Record peak power, Record day energy, Best day this month, voltage / current / power for L1 to L3, voltage / current / power for PV1 and PV2, Wi-Fi signal, Bluetooth signal (0 to 100 %, as the inverter reports it) |
| Text sensors | Status, Bluetooth, Day state (Boot, Asleep, Morning, Awake, Evening), PVOutput last upload, Record peak date, Record day date |
| Binary sensors | Touch, PVOutput upload (OK / Problem) |
| Switches | the five display switches above |
| Buttons | Reset records |

## PVOutput

Set `pvoutput_api_key` and `pvoutput_system_id` in `secrets.yaml` to switch the upload on.
Every 5 minutes, and only while the inverter is connected, the box sends energy today, power
and the L1 voltage to PVOutput's `addstatus` service. A failed upload is retried on the next
cycle. The API key needs write access, not the read-only key.

## Case

<p align="center">
  <img src="docs/images/exploded.webp" width="680" alt="Exploded view: screws, front plate, OLED, ESP32 board, body and antenna">
</p>

Two printed parts, no supports. The OLED sits behind a window at the top, the Home Assistant
logo is engraved below it, then comes a honeycomb vent, and louvres high up in both sides let the
warm air out. The antenna leaves on the right and USB-C at the bottom. STL files, print settings
and the assembly in four pictures are in **[case/](case/README.md#assembly)**.

<table>
  <tr>
    <td width="50%"><img src="docs/images/render-open.jpg" alt="Case opened: OLED on the front plate, ESP32 in the body, four jumper wires"></td>
    <td width="50%"><img src="docs/images/render-detail.jpg" alt="Close-up of the SMA antenna connector and the honeycomb vent"></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/images/render-wall.jpg" alt="Size comparison next to a light switch"></td>
  </tr>
</table>

### Built

The real thing, printed in PLA and assembled with the screws from a standard M2/M3 assortment:

<table>
  <tr>
    <td width="50%"><img src="docs/images/build/build-display.jpg" alt="OLED mounted on the printed front plate with M2 screws and nuts, jumper wires plugged in"></td>
    <td width="50%"><img src="docs/images/build/build-antenna.jpg" alt="SMA bulkhead connector screwed into the side wall of the body, pigtail to the ESP32 inside"></td>
  </tr>
  <tr>
    <td><b>Display on the front plate</b><br>four M2 screws and nuts, the four jumper wires plugged in</td>
    <td><b>Antenna connector</b><br>the SMA bulkhead sits in the side wall, the pigtail runs to the U.FL socket</td>
  </tr>
  <tr>
    <td><img src="docs/images/build/build-alignment.jpg" alt="Display test frame: a one-pixel border and a centre cross seen through the case window"></td>
    <td><img src="docs/images/build/build-finished.jpg" alt="The finished box in a hand, showing the six-hour history on the display"></td>
  </tr>
  <tr>
    <td><b>Display test frame</b><br>border and cross show that the window sits right on the lit area</td>
    <td><b>Finished</b><br>the six-hour production history on the display</td>
  </tr>
</table>

All dimensions in one drawing, generated from the CAD model:

<p align="center">
  <a href="docs/images/drawing.png"><img src="docs/images/drawing.png" width="100%" alt="Dimensioned drawing: front, right side, section A-A, back, bottom and isometric view"></a>
</p>

## Good to know

<details>
<summary><b>The box searches forever in daylight</b></summary>
<br>
The inverter serves <b>one Bluetooth master at a time</b>. Switch off Sunny Explorer or any phone
logger app. Also check the Bluetooth address and the inverter password (default <code>0000</code>).
</details>

<details>
<summary><b>"Searching" around dusk and dawn</b></summary>
<br>
Normal. From 30 minutes after sunset until 60 minutes before sunrise the box leaves the inverter
alone (the display sleeps then anyway). Outside that window it retries every 30 seconds. The Sunny
Tripower TL from 2013 kept its Bluetooth link at 0 W until the night pause and answered again at
once an hour before sunrise. Other models may switch Bluetooth off earlier when the light goes.
</details>

<details>
<summary><b>The display is black in the evening</b></summary>
<br>
On purpose, to spare the OLED. After "good night" it sleeps until the first watts of the next
day. Switch on "Display demo" in Home Assistant to see it anyway, or switch off
"Display night rest". After power-up it stays on for three minutes in any case.
</details>

<details>
<summary><b>German display, English entities</b></summary>
<br>
<code>language</code> switches the texts on the OLED. The entity names and IDs in Home Assistant
are always English, so automations and dashboards work the same for everybody. ESPHome derives
the ID from the entity name, and renaming entities in the YAML later creates new ones in Home
Assistant. Give them your own display names in Home Assistant instead.
</details>

<details>
<summary><b>Does it work with an ESP32-S3 or C3?</b></summary>
<br>
No. SMA Bluetooth is Classic Bluetooth, which only the original ESP32 has.
</details>

More in the [troubleshooting table](docs/SETUP.md#troubleshooting) of the setup guide.

## Project status

- [x] Firmware, Wi-Fi setup, Home Assistant integration, display and OTA updates run on the hardware
- [x] Firmware in this repository builds in English and German
- [x] Daylight run at a Sunny Tripower TL from 2013: Bluetooth logon, all values, total energy matches the inverter display
- [x] PVOutput upload checked against a live system
- [x] First full day: good night in the evening, Bluetooth link an hour before sunrise, good morning with the first watts, 0 W through the night
- [x] Case test print

## Repository layout

| Path | Content |
| --- | --- |
| [`firmware/`](firmware) | ESPHome configuration and example secrets |
| [`case/`](case) | STL files, parametric CadQuery source, print and assembly notes |
| [`docs/SETUP.md`](docs/SETUP.md) | step-by-step setup guide |
| [`docs/images/`](docs/images) | renders, diagrams and display captures used on this page |
| [`docs/display/`](docs/display) | raw display frames, rendered from the drawing code of the firmware |
| [`docs/src/`](docs/src) | the scripts that generate all graphics |

## Credits

- [esphome_smabluetooth](https://github.com/keerekeerweere/esphome_smabluetooth) by keerekeerweere
  does the actual SMA Bluetooth protocol work. The firmware ships a lightly patched copy in
  [`firmware/components/`](firmware/components/smabluetooth_solar) that starts the morning search
  60 minutes before sunrise and retries calmly every 30 seconds.
- [ESPHome](https://esphome.io) and [Home Assistant](https://www.home-assistant.io).

## License

[MIT](LICENSE)
