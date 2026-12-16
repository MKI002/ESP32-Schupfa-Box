# smabluetooth_solar (patched copy)

A copy of the ESPHome component from
[keerekeerweere/esphome_smabluetooth](https://github.com/keerekeerweere/esphome_smabluetooth)
at commit `14f2a44`, MIT licensed (see `LICENSE`). Three changes, all marked with `schupfa-box`:

- **Earlier start in the morning.** The original only starts looking for the inverter at the
  calculated sunrise. This copy starts `sma_inverter_dawn_margin` earlier (default 60 minutes),
  so the first watts are never missed.
- **Checks the clock every minute at night** instead of every 30 minutes, so the search starts on
  time instead of up to half an hour late. At night it still does not touch Bluetooth at all.
- **One attempt every 30 seconds** while the inverter cannot be reached (morning search, inverter
  switched off), instead of one every 5 seconds after each failed try.

Everything else is unchanged. To compare: `git diff --no-index <upstream>/esphome/components/smabluetooth_solar firmware/components/smabluetooth_solar`.
