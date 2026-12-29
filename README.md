# APPS Plausibility Checker

Firmware for an electric race car's **Accelerator Pedal Position Sensor (APPS) plausibility check**, built for Formula Slug (UC Santa Cruz's FSAE electric vehicle team). Runs on an STM32 target under Mbed OS.

Race cars use two independent pedal sensors so a single sensor failure can't cause unintended acceleration. This firmware reads both, cross-checks them against each other and against their calibrated voltage ranges, and signals a power cut if they disagree for too long. That's the kind of redundant safety check EV rulesets require before a car is allowed on track.

## See it work

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/plausibility-dark.png">
  <img src="docs/plausibility-light.png" alt="Two charts against time. Top: the voltages of both pedal sensors. Bottom: the torque request. A 60 ms glitch on sensor 1 pauses torque but causes no power cut. When sensor 1 drops to 0 V, torque stops at once and the power-cut signal follows 110 ms later, until the sensor recovers.">
</picture>

This is the output of the real `main.cpp`, compiled on a computer against a small stand-in for Mbed OS ([`sim/mbed.h`](sim/mbed.h)) that feeds it simulated pedal voltages. It isn't data from the car. The firmware checks every 10 ms, so the power-cut signal comes on the first check after the 100 ms limit. Reproduce it with `python3 sim/plot.py`.

## How it works

- **Dual-channel ADC sampling**: reads independent analog voltages from two pedal sensors on `PA_4` and `PA_3`
- **Signal normalization**: converts each raw voltage (against a 3.3V ADC reference) into a 0–100% pedal travel percentage
- **Range validation**: flags a sensor as "clamped" if its voltage falls outside its calibrated range (0.25V–2.25V for sensor 0, 0.30V–2.70V for sensor 1)
- **Deviation monitoring**: continuously compares the two sensors; if they diverge by more than 10%, the reading is flagged implausible
- **Grace period + cutoff**: holds back torque as soon as the readings disagree, but only signals a power cut (`Cutting Power: 0` over serial) if the fault lasts longer than 100ms, so brief noise doesn't shut the car down

## Stack

C++ · Mbed OS · STM32 · CMake

## Build

This is an Mbed OS CMake project targeting an STM32 board.

```bash
mbed-tools deploy        # pulls in the mbed-os library
mbed-tools compile -m <YOUR_TARGET> -t GCC_ARM
```

Flash the resulting binary to the board; APPS readings and any implausibility events print over serial.
