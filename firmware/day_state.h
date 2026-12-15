// Day state of the Schupfa Box: decides from the inverter data alone when the
// display is on and when the two rare animations play.
//
//   ASLEEP  --first watts-->  MORNING (good morning, 5 min)  -->  AWAKE
//   AWAKE   --production over-->  EVENING (good night, 5 min)  -->  ASLEEP
//
// "First watts" means: the power rose above the level it had while the box
// was asleep, and stayed there for a minute. Many inverters do not report 0 W
// at night but keep repeating a small value (12 W, 24 W ...), so a fixed
// threshold is not enough.
//
// "Production over" means: the power is low AND has not moved for 20 minutes,
// or the Bluetooth link is gone for that long after a dusk-level reading. A cloud
// does not trigger it: under a cloud the power stays well above the idle
// level, or at least keeps moving.
//
// Plain C++ without ESPHome dependencies, so it can be tested on a PC
// (see firmware/test/day_state_test.cpp).
#pragma once
#include <cmath>
#include <cstdint>

namespace schupfa {

enum class Phase : uint8_t { BOOT, ASLEEP, MORNING, AWAKE, EVENING };

struct DayConfig {
  float wake_w = 10.0f;            // W above the sleeping level that count as production
  float idle_w = 60.0f;            // W; below this the box watches for the end of the day
  float dusk_w = 300.0f;           // W; a link that drops after a reading below this is taken as dusk
  float flat_w = 5.0f;             // W; band in which the power counts as "not moving"
  uint32_t wake_hold_s = 60;       // production has to last this long before the display wakes
  uint32_t idle_hold_s = 20 * 60;  // low and flat (or no link) for this long = end of the day
  uint32_t lost_hold_s = 2 * 3600; // no link for this long, whatever the last power: display off
  uint32_t relink_s = 10 * 60;     // a link that comes back after this long means the inverter woke up
  uint32_t anim_s = 5 * 60;        // length of "good morning" and "good night"
  uint32_t boot_s = 3 * 60;        // display stays on this long after power-up
  uint32_t resleep_s = 4 * 3600;   // without a clock: sleep this long before the next "good morning"
};

class DayState {
 public:
  explicit DayState(const DayConfig &c = DayConfig()) : c_(c) {}

  // Call about once per second.
  //   now_s      uptime in seconds (must not wrap; derive it from a 64-bit timer)
  //   connected  Bluetooth link to the inverter is up
  //   power_w    last AC power in W, NAN if unknown
  //   day        a number that changes once per calendar day (e.g. year * 1000 + day of year),
  //              or -1 while the clock is not set
  void update(uint32_t now_s, bool connected, float power_w, int day) {
    if (!started_) { started_ = true; enter(Phase::BOOT, now_s); lost_since_ = now_s; was_linked_ = false; }
    const bool have = connected && !std::isnan(power_w);

    // --- link bookkeeping
    if (have) {
      if (!was_linked_ && now_s - lost_since_ >= c_.relink_s && phase_ != Phase::BOOT) sleep_min_ = 0.0f;
      was_linked_ = true;
      last_p_ = power_w;
      if (std::isnan(sleep_min_) || power_w < sleep_min_) sleep_min_ = power_w;
    } else if (was_linked_) {
      was_linked_ = false;
      lost_since_ = now_s;
    }

    // --- "first watts": above the sleeping level (or clearly producing) for wake_hold_s
    const bool rising = have && power_w >= c_.wake_w &&
                        (power_w >= c_.idle_w || power_w >= sleep_min_ + c_.wake_w);
    if (!rising) wake_since_ = 0, wake_run_ = false;
    else if (!wake_run_) wake_run_ = true, wake_since_ = now_s;
    const bool woke = wake_run_ && now_s - wake_since_ >= c_.wake_hold_s;

    // --- "production over": low and flat, or no link after a low reading, for idle_hold_s
    bool quiet = false;
    if (have) {
      if (power_w >= c_.idle_w) {
        quiet_run_ = false;
      } else if (!quiet_run_ || std::isnan(lo_)) {
        quiet_run_ = true; quiet_since_ = now_s; lo_ = hi_ = power_w;
      } else {
        if (power_w < lo_) lo_ = power_w;
        if (power_w > hi_) hi_ = power_w;
        if (hi_ - lo_ > c_.flat_w) { quiet_since_ = now_s; lo_ = hi_ = power_w; }
      }
    } else if (!std::isnan(last_p_) && last_p_ < c_.dusk_w) {
      if (!quiet_run_) { quiet_run_ = true; quiet_since_ = now_s; lo_ = hi_ = NAN; }
    } else {
      quiet_run_ = false;
    }
    if (quiet_run_) quiet = now_s - quiet_since_ >= c_.idle_hold_s;
    const bool lost_long = !have && now_s - lost_since_ >= c_.lost_hold_s;

    switch (phase_) {
      case Phase::BOOT:
        if (woke) wake(now_s, day);
        else if (now_s - since_ >= c_.boot_s) sleep(now_s, have ? power_w : NAN);
        break;
      case Phase::ASLEEP:
        if (woke) wake(now_s, day);
        break;
      case Phase::MORNING:
        if (now_s - since_ >= c_.anim_s) enter(Phase::AWAKE, now_s);
        break;
      case Phase::AWAKE:
        if (quiet) { enter(Phase::EVENING, now_s); sleep_min_ = have ? power_w : NAN; wake_run_ = false; }
        else if (lost_long) sleep(now_s, NAN);
        break;
      case Phase::EVENING:
        if (woke) enter(Phase::AWAKE, now_s);
        else if (now_s - since_ >= c_.anim_s) sleep(now_s, have ? power_w : NAN);
        break;
    }
  }

  Phase phase() const { return phase_; }
  bool display_on() const { return phase_ != Phase::ASLEEP; }
  bool show_morning() const { return phase_ == Phase::MORNING; }
  bool show_night() const { return phase_ == Phase::EVENING; }
  bool producing() const { return phase_ == Phase::MORNING || phase_ == Phase::AWAKE; }
  // Seconds since the current phase began (for the animations).
  uint32_t phase_age(uint32_t now_s) const { return now_s - since_; }

  // Day of the last "good morning". Keep it in flash and hand it back after a
  // restart, so an update in the afternoon does not play the animation again.
  int morning_day() const { return morning_day_; }
  void set_morning_day(int day) { morning_day_ = day; }

 private:
  void enter(Phase p, uint32_t now_s) { phase_ = p; since_ = now_s; }

  void sleep(uint32_t now_s, float level) {
    enter(Phase::ASLEEP, now_s);
    sleep_min_ = level;  // NAN: the next reading sets the level
    wake_run_ = false;
    quiet_run_ = false;
  }

  void wake(uint32_t now_s, int day) {
    bool morning;
    if (day >= 0) morning = day != morning_day_;
    else morning = !morning_seen_ || (phase_ == Phase::ASLEEP && now_s - since_ >= c_.resleep_s);
    quiet_run_ = false;
    if (morning) {
      morning_seen_ = true;
      if (day >= 0) morning_day_ = day;
      enter(Phase::MORNING, now_s);
    } else {
      enter(Phase::AWAKE, now_s);
    }
  }

  DayConfig c_;
  Phase phase_ = Phase::BOOT;
  bool started_ = false, was_linked_ = false, wake_run_ = false, quiet_run_ = false, morning_seen_ = false;
  uint32_t since_ = 0, lost_since_ = 0, wake_since_ = 0, quiet_since_ = 0;
  float last_p_ = NAN, sleep_min_ = NAN, lo_ = NAN, hi_ = NAN;
  int morning_day_ = -1;
};

// The firmware's instance. ESPHome emits its globals before the includes,
// so a DayState cannot be an ESPHome global; the YAML uses this instead.
inline DayState &day() {
  static DayState d;
  return d;
}

}  // namespace schupfa
