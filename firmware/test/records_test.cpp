// Host test for firmware/records.h.
//   g++ -std=c++17 -Wall -Wextra -o /tmp/records_test firmware/test/records_test.cpp && /tmp/records_test
#include "../records.h"
#include <cstdio>

using namespace schupfa;

static int fails = 0;
static void check(bool ok, const char *what) { printf("  %s  %s\n", ok ? "ok  " : "FAIL", what); if (!ok) fails++; }

// One production day: power as a bow up to `peak`, energy growing to `kwh`, then over.
static int day(Records &r, uint32_t &now, int32_t d, float peak, float kwh, Party *seen) {
  int parties = 0;
  for (int s = 0; s <= 36000; s += 10, now += 10) {
    float f = s / 36000.0f, kw = peak * std::sin(3.14159f * f);
    Party p = r.update(now, d, kw, kwh * f, false);
    if (p != Party::NONE) { parties++; if (seen) *seen = p; }
  }
  Party p = r.update(now, d, 0.1f, kwh, true);
  if (p != Party::NONE) { parties++; if (seen) *seen = p; }
  return parties;
}

int main() {
  Records r; uint32_t now = 1000; Party seen = Party::NONE;

  check(day(r, now, 20260601, 6.0f, 40.0f, &seen) == 0, "empty records fill silently");
  check(r.v.peak_kw > 5.9f && r.v.day_kwh == 40.0f && r.v.month_kwh == 40.0f, "first day sets all three");

  check(day(r, now, 20260602, 5.0f, 30.0f, nullptr) == 0, "a weaker day changes nothing");
  check(r.v.day_kwh == 40.0f && r.v.day_day == 20260601, "best day stays");

  seen = Party::NONE;
  int n = day(r, now, 20260603, 7.0f, 38.0f, &seen);
  check(n == 1 && seen == Party::PEAK && r.v.peak_day == 20260603, "higher peak: fireworks once, not per creeping value");

  seen = Party::NONE;
  n = day(r, now, 20260610, 7.5f, 45.0f, &seen);
  check(n == 2, "peak and best day on one day: two parties");
  check(seen == Party::DAY && r.v.day_kwh == 45.0f, "best day is celebrated at the end of production");

  // the end of production repeats (reboot in the evening): judged only once
  check(r.update(now, 20260610, 0.1f, 45.0f, true) == Party::NONE, "same day is not judged twice");

  // new month: first days fill the month silently, from the 8th the month counts
  seen = Party::NONE;
  check(day(r, now, 20260701, 5.0f, 20.0f, nullptr) == 0 && r.v.month_kwh == 20.0f, "new month starts silently");
  check(day(r, now, 20260703, 5.0f, 22.0f, nullptr) == 0, "better day on the 3rd: no month party yet");
  n = day(r, now, 20260712, 5.0f, 25.0f, &seen);
  check(n == 1 && seen == Party::MONTH && r.v.month_kwh == 25.0f, "best day of the month from the 8th: party");
  check(r.v.day_kwh == 45.0f, "all-time best day untouched");

  // no clock, no data
  check(r.update(now, 0, 9.0f, 50.0f, true) == Party::NONE && r.v.peak_kw < 8.0f, "no clock: nothing happens");
  check(r.update(now, 20260713, NAN, NAN, true) == Party::NONE, "no inverter data: nothing happens");

  // a creeping peak on the record day parties once
  Records q; q.v.peak_kw = 5.0f; q.v.peak_day = 20260731; int p = 0;
  for (int s = 0; s < 3600; s += 10) if (q.update(5000 + s, 20260801, 5.1f + s * 0.001f, 1.0f, false) == Party::PEAK) p++;
  check(p == 1 && q.v.peak_kw > 8.0f, "creeping peak: one party, value keeps up");
  check(q.update(9000, 20260802, 8.6f, 1.0f, false) == Party::NONE, "lower value next day is no record");
  check(q.update(9010, 20260802, 8.8f, 1.0f, false) == Party::PEAK, "higher next day parties again");

  r.reset();
  check(r.v.peak_kw == 0 && r.v.day_day == 0, "reset clears everything");

  printf(fails ? "\n%d check(s) failed\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
