# Recordings
All from one Raspberry Pi 5 with a u-blox NEO-7M, 16 December 2026, times in UTC. The files contain no position of the receiver and no network addresses of the lab.

| File | Content | Used for |
|---|---|---|
| `round1-pulses.log` | pulse log during the ten capture variants | Test 2 |
| `irq-vs-pio.csv` | interrupt and PIO timestamp of the same pulses, from chrony's log | Figure 2, Test 2 |
| `round2-pulses.log` | pulse log during the steering variants | Test 3 |
| `cycles-pulses.log`, `cycles.start`, `cycles.end` | pulse log with two heat cycles and its limits | Tests 4 and 5 |
| `temperature.log` | Unix second, CPU and RP1 temperature (0.001 °C), CPU clock (kHz) | Tests 4 and 5 |
| `coast-pulses.log` | pulse log during the simulated GPS losses | Test 5 |
| `qerr-pulses.log`, `qerr-blocks.txt` | pulse log with rounding errors; correction on/off, start, end | Test 6 |
| `longrun-pulses.log`, `longrun-temperature.log` | normal operation of the final software | Test 9 |
| `recorded/` | output of the test scripts as printed at the time | Tests 1, 2, 5, 7, 8 |

Columns of the pulse logs, separated by spaces: `real_ns gap_ns coarse_minus_fine_ns ping_spread_ns ping_rtt_ns pings_used raw_ps phc_off_ns phc_freq_ppb qerr_ps`. Appendix A of the paper explains them. Older files end after `raw_ps`, `phc_off_ns` or `phc_freq_ppb`.

The values of Test 8 were read from the running system. Only the first of the two restarts is recorded, in `recorded/bootcheck.txt`; it belongs to the older interrupt-based setup.
