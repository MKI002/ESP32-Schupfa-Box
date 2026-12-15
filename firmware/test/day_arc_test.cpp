// Host test for firmware/day_arc.h.
//   g++ -std=c++17 -Wall -Wextra -o /tmp/day_arc_test firmware/test/day_arc_test.cpp && /tmp/day_arc_test
#include "../day_arc.h"
#include <cstdio>
#include <cstdlib>

using namespace schupfa;

static int fails = 0;
static void check(bool ok, const char *what) { std::printf("  %s  %s\n", ok ? "ok  " : "FAIL", what); if (!ok) fails++; }
static bool near(int a, int b, int tol) { return std::abs(a - b) <= tol; }

int main() {
  int r, s;
  // Reference times from almanac tables, tolerance 4 minutes.
  std::printf("sunrise and sunset\n");
  check(sun_minutes(350, 48.14f, 11.58f, 1, r, s) && near(r, 7 * 60 + 58, 4) && near(s, 16 * 60 + 21, 4), "Munich, 16 December (CET): about 7:58 and 16:21");
  check(sun_minutes(172, 48.14f, 11.58f, 2, r, s) && near(r, 5 * 60 + 13, 4) && near(s, 21 * 60 + 17, 4), "Munich, 21 June (CEST): about 5:13 and 21:17");
  check(sun_minutes(80, 0.0f, 0.0f, 0, r, s) && near(r, 6 * 60 + 4, 5) && near(s, 18 * 60 + 11, 5), "equator, 21 March (UTC): about 6:04 and 18:11");
  check(!sun_minutes(355, 78.2f, 15.6f, 1, r, s), "Svalbard in December: polar night");

  std::printf("day arc\n");
  DayArc a;
  check(a.progress(12 * 60, 8 * 60, 16 * 60) == 0.5f, "nothing learned: calculated day, noon is the middle");
  check(a.progress(12 * 60, -1, -1) == 0.5f, "nothing learned, no position: 8 to 16 o'clock");
  check(a.progress(6 * 60, 8 * 60, 16 * 60) == 0.0f && a.progress(20 * 60, 8 * 60, 16 * 60) == 1.0f, "clamped before and after the day");
  a.on_first_watts(8 * 60 + 40, 349);
  a.on_production_over(16 * 60 + 30, 20);
  check(a.start_min == 520 && a.end_min == 970, "learned 8:40 to 16:10");
  check(a.progress(8 * 60 + 40, 8 * 60, 16 * 60) == 0.0f && a.progress(16 * 60 + 10, 8 * 60, 16 * 60) == 1.0f, "learned ends are used instead of the calculated ones");
  a.on_first_watts(8 * 60 + 50, 350);
  a.on_production_over(8 * 60 + 45, 20);
  check(a.end_min == 970, "false alarm right after the start does not overwrite the end");
  a.end_min = 8 * 60 + 55;
  check(a.progress(9 * 60 + 5, -1, -1) == 0.5f, "absurdly short learned day is stretched to 30 minutes");
  std::printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
