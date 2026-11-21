#!/usr/bin/env python3
"""Measure gaps between KEY_C release and next press. Read-only, no grab."""
import select, sys, time
import evdev
from evdev import ecodes as e

PATH = "/dev/input/by-id/usb-ROYUAN_Akko_Multi-modes_Keyboard-B-event-kbd"
KEY = e.KEY_C
DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 30

dev = evdev.InputDevice(PATH)
print(f"Listening on {dev.name} for {DURATION:.0f}s. Type c a lot (single and real double cc).")
end = time.time() + DURATION
last_up = None
gaps = []
while time.time() < end:
    r, _, _ = select.select([dev], [], [], 0.5)
    if not r:
        continue
    for ev in dev.read():
        if ev.type != e.EV_KEY or ev.code != KEY:
            continue
        t = ev.timestamp()
        if ev.value == 1 and last_up is not None:
            gap = (t - last_up) * 1000
            gaps.append(gap)
            flag = "  <-- likely chatter" if gap < 60 else ""
            print(f"release->press gap: {gap:7.1f} ms{flag}")
        elif ev.value == 0:
            last_up = t

if gaps:
    s = sorted(gaps)
    print("\nAll gaps sorted (ms):", ", ".join(f"{g:.0f}" for g in s))
    print(f"Under 60 ms: {sum(g < 60 for g in s)} of {len(s)}")
