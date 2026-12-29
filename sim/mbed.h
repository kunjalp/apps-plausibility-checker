// A stand-in for Mbed OS so main.cpp, unchanged, can run on a computer.
// It feeds the firmware simulated pedal voltages on a virtual clock and logs its output.
#pragma once
#include <chrono>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace sim {
inline long now_ms = 0;
constexpr long END_MS = 2400;

// Pedal travel over time (0 to 1): press, hold, release.
inline float pedal(float t) {
    auto ramp = [](float x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); };
    return 0.05f + 0.65f * ramp((t - 200) / 500) - 0.55f * ramp((t - 1980) / 300);
}
inline float volts(int sensor) {
    float t = now_ms, p = pedal(t);
    if (sensor == 0) return 0.25f + p * 2.00f;
    if (t >= 900 && t < 960) p += 0.20f;      // 60 ms glitch: shorter than the 100 ms limit
    if (t >= 1300 && t < 1850) return 0.0f;   // broken wire: sensor 1 reads 0 V for 550 ms
    return 0.30f + p * 2.40f;
}
// Stamp every printf with the virtual time, one record per line.
inline int log(const char* f, ...) {
    char b[256]; va_list a; va_start(a, f); int n = vsnprintf(b, sizeof b, f, a); va_end(a);
    if (n > 0 && b[std::strlen(b) - 1] == '\n') b[std::strlen(b) - 1] = 0;
    std::fprintf(stdout, "%ld %s\n", now_ms, b);
    return n;
}
}  // namespace sim

enum PinName { PA_3, PA_4 };
struct AnalogIn {
    int sensor;
    AnalogIn(PinName p) : sensor(p == PA_4 ? 0 : 1) {}
    float read() { return sim::volts(sensor) / 3.3f; }
};
struct Timer {
    long t0 = 0;
    void start() { t0 = sim::now_ms; }
    void reset() { t0 = sim::now_ms; }
    std::chrono::microseconds elapsed_time() const { return std::chrono::milliseconds(sim::now_ms - t0); }
};
namespace ThisThread {
inline void sleep_for(std::chrono::milliseconds d) {
    sim::now_ms += d.count();
    if (sim::now_ms > sim::END_MS) std::exit(0);
}
}
#define printf sim::log
