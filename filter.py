#!/usr/bin/env python3
"""Debounce chattering keys. Grabs keyboard, forwards via uinput.
Usage: filter.py THRESHOLD_MS DURATION_S   (DURATION 0 = run forever)
"""
import os, select, sys, time
import evdev
from evdev import ecodes as ec

PATH = "/dev/input/by-id/usb-ROYUAN_Akko_Multi-modes_Keyboard-B-event-kbd"
KEYS = {ec.KEY_C: "c"}
THRESHOLD_MS = float(sys.argv[1]) if len(sys.argv) > 1 else 50
DURATION = float(sys.argv[2]) if len(sys.argv) > 2 else 60
NEAR_MISS_MS = 150  # log passed presses under this gap, for tuning


def log(msg):
    print(msg, flush=True)


# Wait for keyboard (boot, unplugged, or in wireless mode). Log once.
if not os.path.exists(PATH):
    log(f"Waiting for keyboard: {PATH}")
    while not os.path.exists(PATH):
        time.sleep(2)
    time.sleep(0.5)

dev = evdev.InputDevice(PATH)
ui = evdev.UInput.from_device(dev, name="chatter-filtered-keyboard")
last_up = {}
suppressing = set()
dropped = 0
dev.grab()
log(f"Filtering {dev.name}, threshold {THRESHOLD_MS} ms, "
    f"{'forever' if DURATION == 0 else f'{DURATION:.0f}s'}.")
end = time.time() + DURATION if DURATION else None
try:
    while end is None or time.time() < end:
        r, _, _ = select.select([dev], [], [], 0.5)
        if not r:
            continue
        for ev in dev.read():
            if ev.type == ec.EV_KEY and ev.code in KEYS:
                t = ev.timestamp()
                name = KEYS[ev.code]
                if ev.value == 1:
                    lu = last_up.get(ev.code)
                    gap = (t - lu) * 1000 if lu is not None else None
                    if gap is not None and gap < THRESHOLD_MS:
                        suppressing.add(ev.code)
                        dropped += 1
                        log(f"DROPPED {name} chatter: {gap:.1f} ms (total dropped: {dropped})")
                        continue
                    if gap is not None and gap < NEAR_MISS_MS:
                        log(f"passed  {name} fast press: {gap:.1f} ms")
                elif ev.value == 2 and ev.code in suppressing:
                    continue
                elif ev.value == 0:
                    if ev.code in suppressing:
                        suppressing.discard(ev.code)
                        continue
                    last_up[ev.code] = t
            ui.write_event(ev)
except OSError as err:
    log(f"Keyboard disconnected ({err}), exiting for restart.")
    sys.exit(1)
finally:
    try:
        dev.ungrab()
    except OSError:
        pass
    ui.close()
    log(f"Released keyboard. Dropped this run: {dropped}")
