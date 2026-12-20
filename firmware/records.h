#pragma once
// Records: the highest peak power, the best day and the best day of the month, and
// when to celebrate one with fireworks on the display. Pure logic, no ESPHome, tested
// on the PC (see firmware/test/records_test.cpp).
//
// Peak power: a new record is set as soon as the power is higher; fireworks right
//   away when it beats the record of an earlier day, so once per day (the power keeps
//   creeping up on a good day, those updates are silent).
// Day energy: only certain when the production is over (the "good night" moment), so
//   the best day and the best day of the month are judged then, once per day.
//   The month is only celebrated from the 8th on, so the first days of a month do
//   not count as "best day of the month" by default.
// A record of 0 means "unknown": the first value just fills it, without fireworks.
#include <cmath>
#include <cstdint>

namespace schupfa {

struct RecordValues {
  float peak_kw = 0;      int32_t peak_day = 0;   // days as yyyymmdd, 0 = none
  float day_kwh = 0;      int32_t day_day = 0;
  float month_kwh = 0;    int32_t month_day = 0;
  int32_t closed_day = 0;                         // last day judged at the end of production
};

enum class Party : uint8_t { NONE, PEAK, DAY, MONTH };

class Records {
 public:
  RecordValues v;
  float today_peak = 0;

  // now: seconds (monotonic); day: yyyymmdd from the clock, 0 while unknown;
  // kw / kwh: power and energy today, NAN without inverter data;
  // over: true once the production of the day is over.
  // Returns what to celebrate; changed() tells whether v has to be saved.
  Party update(uint32_t /*now*/, int32_t day, float kw, float kwh, bool over) {
    changed_ = false;
    if (day <= 0) return Party::NONE;
    if (day != today_) { today_ = day; today_peak = 0; }
    Party p = Party::NONE;
    if (!std::isnan(kw) && kw > 0) {
      if (kw > today_peak) today_peak = kw;
      if (kw > v.peak_kw) {
        const bool earlier = v.peak_kw > 0 && v.peak_day != day;
        v.peak_kw = kw; v.peak_day = day; changed_ = true;
        if (earlier) p = Party::PEAK;
      }
    }
    if (over && v.closed_day != day && !std::isnan(kwh) && kwh > 0) {
      v.closed_day = day; changed_ = true;
      if (v.month_day / 100 != day / 100) { v.month_kwh = 0; v.month_day = 0; }
      if (kwh > v.day_kwh) {
        const bool first = v.day_kwh <= 0;
        v.day_kwh = kwh; v.day_day = day;
        if (!first) p = Party::DAY;
      }
      if (kwh > v.month_kwh) {
        const bool first = v.month_kwh <= 0;
        v.month_kwh = kwh; v.month_day = day;
        if (!first && p == Party::NONE && day % 100 >= 8) p = Party::MONTH;
      }
    }
    return p;
  }
  bool changed() const { return changed_; }
  void reset() { v = RecordValues(); today_peak = 0; }

 private:
  int32_t today_ = 0;
  bool changed_ = false;
};

inline Records &records() { static Records r; return r; }

}  // namespace schupfa
