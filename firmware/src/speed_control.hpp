#pragma once
#include <math.h>
#include <stdint.h>

// Shared by the AVR implementation and native behavioral tests. RPM refers to
// the platter, using the current A steps/degree calibration at spindle start.
namespace frikkbot_theta {
constexpr float MAX_STEP_HZ = 20000.0f;
constexpr uint32_t TIMER_HZ = 2000000UL;
constexpr uint16_t MIN_INTERVAL_TICKS = 100;

inline bool valid_request(float rpm, float acceleration, float scale) {
  const float rate = rpm * scale * 6.0f;
  return isfinite(rpm) && rpm >= 0 && isfinite(acceleration) && acceleration > 0
      && isfinite(scale) && scale > 0 && rate <= MAX_STEP_HZ
      && (rpm == 0 || rate >= TIMER_HZ / 4294967040.0f);
}

struct SpeedControl {
  float target = 0, current = 0, acceleration = 10, scale = 0;

  void reset() { target = current = 0; }
  void request(float rpm, bool anticlockwise, float ramp, float steps_per_degree) {
    target = anticlockwise ? rpm : -rpm;
    acceleration = ramp;
    scale = steps_per_degree;
  }
  void advance(float seconds) {
    if (!isfinite(seconds) || seconds <= 0) return;
    // A delayed foreground task must not cause one large speed jump.
    if (seconds > 0.05f) seconds = 0.05f;
    const float desired = current * target < 0 ? 0 : target;
    const float change = acceleration * seconds;
    if (current < desired) current = fminf(current + change, desired);
    else if (current > desired) current = fmaxf(current - change, desired);
  }
  bool stopped() const { return target == 0 && current == 0; }
  float step_hz() const { return fabsf(current) * scale * 6.0f; }
};

inline uint32_t ticks_for_rate(float rate) {
  if (!isfinite(rate) || rate < TIMER_HZ / 4294967040.0f || rate > MAX_STEP_HZ) return 0;
  const double ticks = (double)TIMER_HZ / rate;
  if (ticks >= 4294967040.0) return UINT32_MAX;
  const uint32_t result = (uint32_t)(ticks + 0.5);
  return result < MIN_INTERVAL_TICKS ? MIN_INTERVAL_TICKS : result;
}

inline uint16_t take_interval(uint32_t &remaining) {
  uint16_t chunk = remaining > 65535UL ? 65535U : (uint16_t)remaining;
  // Avoid a tiny last remainder that could put the compare behind the ISR.
  if (remaining > 65535UL && remaining - chunk < MIN_INTERVAL_TICKS)
    chunk -= MIN_INTERVAL_TICKS;
  remaining -= chunk;
  return chunk;
}
}
