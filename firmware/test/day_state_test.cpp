// Host test for firmware/day_state.h: feeds simulated days into the state machine.
//   g++ -std=c++17 -Wall -Wextra -o /tmp/day_state_test firmware/test/day_state_test.cpp && /tmp/day_state_test
#include "../day_state.h"
#include <cstdio>
#include <functional>
#include <string>
#include <vector>

using namespace schupfa;

struct Sample { bool link; float w; };
using Trace = std::function<Sample(uint32_t)>;  // seconds since start -> reading

struct Result {
  int mornings = 0, nights = 0; uint32_t on_s = 0;
  std::vector<std::pair<uint32_t, Phase>> log;
};

static const char *name(Phase p) {
  switch (p) { case Phase::BOOT: return "BOOT"; case Phase::ASLEEP: return "ASLEEP"; case Phase::MORNING: return "MORNING";
               case Phase::AWAKE: return "AWAKE"; default: return "EVENING"; }
}

// The inverter is polled every `poll` seconds; between polls the last value stays.
static Result run(DayState &d, const Trace &t, uint32_t from, uint32_t to, const std::function<int(uint32_t)> &day, uint32_t poll = 30) {
  Result r; Sample cur{false, NAN}; Phase last = d.phase(); bool first = true;
  for (uint32_t s = from; s < to; s++) {
    if ((s - from) % poll == 0) cur = t(s);
    d.update(s, cur.link, cur.w, day(s));
    if (first || d.phase() != last) {
      if (d.phase() == Phase::MORNING) r.mornings++;
      if (d.phase() == Phase::EVENING) r.nights++;
      r.log.push_back({s, d.phase()}); last = d.phase(); first = false;
    }
    if (d.display_on()) r.on_s++;
  }
  return r;
}

static int fails = 0;
static void check(bool ok, const char *what) { std::printf("  %s  %s\n", ok ? "ok  " : "FAIL", what); if (!ok) fails++; }
static void dump(const Result &r) {
  for (auto &e : r.log) std::printf("    %02u:%02u:%02u %s\n", e.first / 3600 % 24, e.first / 60 % 60, e.first % 60, name(e.second));
}
static uint32_t H(float h) { return (uint32_t) (h * 3600); }
static float hours(uint32_t s) { return s / 3600.0f; }
static int by_date(uint32_t s) { return 2026000 + 349 + (int) (s / 86400); }
static int no_clock(uint32_t) { return -1; }

// Bell-shaped production between sunrise and sunset, peak in W.
static float sun(float h, float rise, float set, float peak) {
  if (h <= rise || h >= set) return 0;
  float x = std::sin((h - rise) / (set - rise) * 3.14159265f);
  return peak * x * x;
}

int main() {
  // 1. Normal winter day. Inverter Bluetooth is off at night, clouds at noon, deep dip in a shower.
  {
    std::printf("1. normal day, link off at night, clouds\n");
    Trace t = [](uint32_t s) {
      float h = std::fmod(hours(s), 24.0f); float w = sun(h, 7.8f, 16.6f, 4200);
      if (w < 4) return Sample{false, NAN};                       // inverter off
      if (h > 11.0f && h < 11.4f) w *= 0.12f;                     // thick cloud, about 500 W
      if (h > 13.0f && h < 13.15f) w = 35 + 12 * std::sin(s / 40.0f);  // shower: very low but moving
      return Sample{true, w};
    };
    DayState d; Result r = run(d, t, H(3), H(27), by_date); dump(r);
    check(r.mornings == 1, "one good morning");
    check(r.nights == 1, "one good night");
    check(r.on_s > H(7.5f) && r.on_s < H(10), "display on only during the day");
    Result r2 = run(d, t, H(27), H(51), by_date);
    check(r2.mornings == 1 && r2.nights == 1, "second day: again one of each");
  }
  // 2. Inverter keeps reporting a flat 12 W all night and the link never drops.
  {
    std::printf("2. flat 12 W at night, link stays up\n");
    Trace t = [](uint32_t s) { float h = std::fmod(hours(s), 24.0f); float w = sun(h, 7.8f, 16.6f, 4200); return Sample{true, w < 12 ? 12.0f : w}; };
    DayState d; Result r = run(d, t, H(3), H(27), by_date); dump(r);
    check(r.mornings == 1 && r.nights == 1, "one good morning, one good night");
    check(d.phase() == Phase::ASLEEP, "asleep in the night although 12 W are reported");
    Result r2 = run(d, t, H(27), H(51), by_date);
    check(r2.mornings == 1 && r2.nights == 1, "second day: wakes from the 12 W floor, one of each");
  }
  // 3. Same with 24 W and no clock (no Wi-Fi).
  {
    std::printf("3. flat 24 W at night, no clock\n");
    Trace t = [](uint32_t s) { float h = std::fmod(hours(s), 24.0f); float w = sun(h, 7.8f, 16.6f, 4200); return Sample{true, w < 24 ? 24.0f : w}; };
    DayState d; Result r = run(d, t, H(3), H(51), no_clock); dump(r);
    check(r.mornings == 2 && r.nights == 2, "two days: two mornings, two nights");
  }
  // 4. Cloud: 5 minutes flat at 20 W in the middle of the day.
  {
    std::printf("4. five flat minutes at 20 W at noon\n");
    Trace t = [](uint32_t s) { float h = hours(s); return Sample{true, (h > 12.0f && h < 12.0f + 5 / 60.0f) ? 20.0f : 2500.0f}; };
    DayState d; Result r = run(d, t, H(10), H(14), by_date); dump(r);
    check(r.nights == 0 && d.display_on(), "display stays on, no good night");
  }
  // 5. Bluetooth drops for 30 minutes at 3 kW, later for 3 hours.
  {
    std::printf("5. link lost at 3 kW\n");
    Trace t = [](uint32_t s) { float h = hours(s); bool lost = (h > 10.0f && h < 10.5f) || (h > 11.0f && h < 14.0f); return Sample{!lost, lost ? NAN : 3000.0f}; };
    DayState d; Result a = run(d, t, H(9), H(10.9f), by_date);
    check(a.nights == 0 && d.display_on(), "30 minutes without link: display stays on");
    Result b = run(d, t, H(10.9f), H(13.9f), by_date);
    check(b.nights == 0 && !d.display_on(), "3 hours without link: display off, no good night");
    Result c = run(d, t, H(13.9f), H(14.5f), by_date); dump(a); dump(b); dump(c);
    check(c.mornings == 0 && d.phase() == Phase::AWAKE, "link back: display on again, no second good morning");
  }
  // 6. Power-up at night, inverter unreachable.
  {
    std::printf("6. power-up at night, no link\n");
    Trace t = [](uint32_t) { return Sample{false, NAN}; };
    DayState d; Result r = run(d, t, H(1), H(3), by_date); dump(r);
    check(r.mornings == 0 && r.nights == 0 && !d.display_on(), "no animation, display off");
    check(r.on_s >= 170 && r.on_s <= 190, "display was on for about 3 minutes after power-up");
  }
  // 7. Power-up at night, link up with a flat 24 W.
  {
    std::printf("7. power-up at night, flat 24 W\n");
    Trace t = [](uint32_t) { return Sample{true, 24.0f}; };
    DayState d; Result r = run(d, t, H(1), H(5), by_date); dump(r);
    check(r.mornings == 0 && r.nights == 0 && !d.display_on(), "no animation, display off");
  }
  // 8. Restart (update) in the afternoon, good morning already played today.
  {
    std::printf("8. restart in the afternoon\n");
    Trace t = [](uint32_t) { return Sample{true, 2000.0f}; };
    DayState d; d.set_morning_day(by_date(H(14))); Result r = run(d, t, H(14), H(15), by_date); dump(r);
    check(r.mornings == 0 && d.phase() == Phase::AWAKE, "no second good morning");
    DayState e; Result r2 = run(e, t, H(14), H(15), by_date);
    check(r2.mornings == 1, "first start of the day: good morning plays");
  }
  // 9. Snow on the modules: inverter is on but delivers 0 to 6 W all day.
  {
    std::printf("9. snow day, 0 to 6 W\n");
    Trace t = [](uint32_t s) { float h = std::fmod(hours(s), 24.0f); if (h < 8 || h > 16) return Sample{false, NAN}; return Sample{true, 3 + 3 * std::sin(s / 300.0f)}; };
    DayState d; Result r = run(d, t, H(3), H(27), by_date); dump(r);
    check(r.mornings == 0 && r.nights == 0, "nothing comes in: no animations");
  }
  // 10. Dusk: slow decline, then the link drops. Good night must start about 20 minutes later.
  {
    std::printf("10. timing at dusk\n");
    Trace t = [](uint32_t s) { float h = hours(s); if (h < 16.0f) return Sample{true, 800.0f};
                               float w = 800 * (1 - (h - 16.0f) / 0.75f); if (w < 5) return Sample{false, NAN}; return Sample{true, w}; };
    DayState d; d.set_morning_day(by_date(H(15))); Result r = run(d, t, H(15), H(19), by_date); dump(r);
    uint32_t night = 0, off = 0;
    for (auto &e : r.log) { if (e.second == Phase::EVENING) night = e.first; if (e.second == Phase::ASLEEP) off = e.first; }
    check(night > H(16.75f) + 15 * 60 && night < H(16.75f) + 25 * 60, "good night about 20 minutes after the last watts");
    check(off - night >= 295 && off - night <= 305, "good night lasts 5 minutes, then the display is off");
  }
  std::printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
