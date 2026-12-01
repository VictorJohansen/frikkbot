#include "../inc/MarlinConfig.h"
#include "theta_spindle.h"
#include "theta_speed_control.hpp"
#include "../MarlinCore.h"
#include "../gcode/parser.h"
#include "../module/planner.h"
#include "../module/stepper.h"
#include "../HAL/shared/Delay.h"
#include <avr/interrupt.h>
#include <util/atomic.h>

static_assert(F_CPU == 16000000UL && NUM_SERVOS == 0, "Theta requires the free AVR Timer3");
static_assert(I_STEP_PIN == 26 && I_DIR_PIN == 28 && I_ENABLE_PIN == 24,
              "Theta spindle must own the existing E0 STEP/DIR/ENABLE pins");
static_assert(MINIMUM_STEPPER_PULSE == 4 && !INVERT_I_STEP_PIN && !INVERT_I_DIR,
              "Reviewed theta electrical polarity/timing changed");

namespace frikkbot_theta {
static volatile bool owns_motor = false;
static volatile uint32_t period_ticks = 0;
static uint32_t remaining_ticks = 0;
static bool timer_running = false;
static bool timer_anticlockwise = false;
static uint32_t updated_us = 0;
static SpeedControl speed;

bool active() { return owns_motor; }

static void timer_off() {
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    TIMSK3 &= ~_BV(OCIE3A);
    TCCR3B = 0;
    WRITE(I_STEP_PIN, LOW);
    timer_running = false;
  }
}

void init() {
  timer_off();
  TCCR3A = TCCR3C = 0;
  SET_OUTPUT(I_STEP_PIN);
  SET_OUTPUT(I_DIR_PIN);
  SET_OUTPUT(I_ENABLE_PIN);
  WRITE(I_STEP_PIN, LOW);
  WRITE(I_ENABLE_PIN, !I_ENABLE_ON);
  speed.reset();
  owns_motor = false;
}

void stop_now() {
  timer_off();
  WRITE(I_ENABLE_PIN, !I_ENABLE_ON);
  speed.reset();
  owns_motor = false;
}

static void apply_rate(float rate, bool anticlockwise) {
  const uint32_t ticks = ticks_for_rate(rate);
  if (!ticks) { timer_off(); return; }
  if (!timer_running || timer_anticlockwise != anticlockwise) {
    timer_off();
    // No edge can occur within the direction hold/setup intervals.
    DELAY_US(10);
    WRITE(I_DIR_PIN, anticlockwise ? HIGH : LOW);
    WRITE(I_ENABLE_PIN, I_ENABLE_ON);
    DELAY_US(10);
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
      period_ticks = ticks;
      remaining_ticks = ticks;
      const uint16_t first = take_interval(remaining_ticks);
      TCCR3A = TCCR3C = 0;
      TCCR3B = 0;
      TCNT3 = 0;
      OCR3A = first;
      TIFR3 = _BV(OCF3A);
      timer_anticlockwise = anticlockwise;
      timer_running = true;
      TIMSK3 |= _BV(OCIE3A);
      TCCR3B = _BV(CS31); // Free-running Timer3, 16 MHz / 8 = 2 MHz.
    }
  }
  else {
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
      period_ticks = ticks;
      if (remaining_ticks > ticks) remaining_ticks = ticks;
    }
  }
}

void tick() {
  if (!owns_motor) return;
  const uint32_t now = micros();
  const uint32_t elapsed = now - updated_us;
  if (elapsed < 5000UL) return;
  updated_us = now;
  speed.advance(elapsed * 0.000001f);
  if (speed.stopped()) { stop_now(); return; }
  apply_rate(speed.step_hz(), speed.current > 0);
}

// Called only by the Timer3 ISR. Never parses, allocates, computes floating
// point, or touches H/R. The 20 kHz implementation ceiling reserves CPU time
// for Marlin's planner, serial emergency parser, and H/R interrupts.
void timer_interrupt() {
  if (!remaining_ticks) {
    WRITE(I_STEP_PIN, HIGH);
    DELAY_US(4);
    WRITE(I_STEP_PIN, LOW);
    remaining_ticks = period_ticks;
  }
  const uint16_t interval = take_interval(remaining_ticks);
  const uint16_t previous = OCR3A;
  const uint16_t now = TCNT3;
  const uint16_t latency = now - previous;
  // Preserve hardware timing under normal latency. If another ISR delayed us,
  // rebase by a full interval instead of generating catch-up pulse bursts.
  OCR3A = (uint32_t)latency + 16 >= interval ? now + interval : previous + interval;
}

void report() {
  SERIAL_ECHOPGM("Theta spindle target RPM: "); SERIAL_ECHO(speed.target);
  SERIAL_ECHOPGM(" ramp RPM: "); SERIAL_ECHO(speed.current);
  SERIAL_ECHOPGM(" acceleration RPM/s: "); SERIAL_ECHO(speed.acceleration);
  SERIAL_ECHOLNPGM(" (commanded, no speed feedback)");
}

void command(bool anticlockwise) {
  if (!parser.seenval('S')) {
    SERIAL_ERROR_MSG("Theta spindle requires S in platter RPM");
    return;
  }
  const float rpm = parser.value_float();
  const float ramp = parser.seenval('R') ? parser.value_float() : 10.0f;
  const float scale = planner.settings.axis_steps_per_mm[I_AXIS];
  if (!valid_request(rpm, ramp, scale)) {
    SERIAL_ERROR_MSG("Invalid theta RPM/ramp/calibration or step rate exceeds 20000 pulses/s");
    return;
  }
  if (!owns_motor) {
    planner.synchronize(); // Complete any queued positional A motion first.
    speed.reset();
    updated_us = micros();
    owns_motor = rpm > 0;
  }
  speed.request(rpm, anticlockwise, ramp, scale);
  if (speed.stopped()) stop_now();
  report();
}

void stop_command() {
  planner.synchronize(); // Normal M5 occurs after earlier linear moves.
  speed.target = 0;
  while (owns_motor) idle();
  report();
}
}

ISR(TIMER3_COMPA_vect) { frikkbot_theta::timer_interrupt(); }
