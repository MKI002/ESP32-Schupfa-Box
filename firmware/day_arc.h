// Day arc of the Live page: where the sun sits on its bow between the start
// and the end of the production day.
//
// The box learns both ends from the inverter: the minute the first watts came
// in and the minute production was over. Today's start is used as soon as it
// is known; the end is yesterday's. Before anything has been learned (first
// day) the calculated sunrise and sunset are used instead.
//
// Plain C++ without ESPHome dependencies (see firmware/test/day_arc_test.cpp).
#pragma once
#include <cmath>

namespace schupfa {

// Sunrise and sunset in minutes after local midnight for a day of the year
// (1..366), a position in degrees and the offset of local time to UTC in
// hours. Accurate to a few minutes, which is plenty for a 128 pixel bow.
// Returns false in polar night or midnight sun.
inline bool sun_minutes(int day_of_year, float lat_deg, float lon_deg, float utc_offset_h, int &rise_min, int &set_min) {
  const float PI_F = 3.14159265f;
  const float g = 2.0f * PI_F * (day_of_year - 1) / 365.0f;
  // Declination and equation of time (Spencer's series)
  const float decl = 0.006918f - 0.399912f * std::cos(g) + 0.070257f * std::sin(g) - 0.006758f * std::cos(2 * g) +
                     0.000907f * std::sin(2 * g) - 0.002697f * std::cos(3 * g) + 0.00148f * std::sin(3 * g);
  const float eot_min = 229.18f * (0.000075f + 0.001868f * std::cos(g) - 0.032077f * std::sin(g) -
                                   0.014615f * std::cos(2 * g) - 0.040849f * std::sin(2 * g));
  const float lat = lat_deg * PI_F / 180.0f;
  // Sun 0.833 degrees below the horizon: refraction and the size of the disc
  const float cos_h = (std::cos(90.833f * PI_F / 180.0f) - std::sin(lat) * std::sin(decl)) / (std::cos(lat) * std::cos(decl));
  if (cos_h > 1.0f || cos_h < -1.0f) return false;
  const float half_day_min = std::acos(cos_h) * 180.0f / PI_F * 4.0f;
  const float noon_min = 720.0f - 4.0f * lon_deg - eot_min + utc_offset_h * 60.0f;
  rise_min = (int) std::lround(noon_min - half_day_min);
  set_min = (int) std::lround(noon_min + half_day_min);
  return true;
}

struct DayArc {
  // Learned ends of the production day in minutes after midnight, -1 = unknown.
  // Keep both in flash (one write each per day).
  int start_min = -1;
  int end_min = -1;
  int start_day = -1;  // day number of the learned start, to know whether it is today's

  // Call when the first watts of the day arrive.
  void on_first_watts(int now_min, int day) { start_min = now_min; start_day = day; }
  // Call when production is over; quiet_min = minutes it took to be sure.
  void on_production_over(int now_min, int quiet_min) {
    int e = now_min - quiet_min;
    if (start_min >= 0 && e <= start_min) return;  // a false alarm early in the day teaches nothing
    end_min = e;
  }

  // Share of the day that has passed, 0..1. fallback_*: calculated sunrise and
  // sunset, or -1 if unknown (then a plain 8:00 to 16:00 day is assumed).
  float progress(int now_min, int fallback_start, int fallback_end) const {
    int s = start_min >= 0 ? start_min : (fallback_start >= 0 ? fallback_start : 8 * 60);
    int e = end_min >= 0 ? end_min : (fallback_end >= 0 ? fallback_end : 16 * 60);
    if (e <= s + 30) e = s + 30;  // never divide by a day shorter than half an hour
    float f = (float) (now_min - s) / (float) (e - s);
    return f < 0.0f ? 0.0f : (f > 1.0f ? 1.0f : f);
  }
};

}  // namespace schupfa
