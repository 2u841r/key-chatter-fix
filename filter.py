#!/usr/bin/env python3
"""Debounce chattering keys. Grabs keyboard, forwards via uinput.
Usage: filter.py THRESHOLD_MS DURATION_S FILTER_KEYS
  DURATION 0 = run forever
  FILTER_KEYS = letters to debounce, e.g. "cqe"
All a-z keys are watched: fast re-presses are logged even if not filtered.
"""
import os, select, sys, time
import evdev
from evdev import ecodes as ec

PATH = "/dev/input/by-id/usb-ROYUAN_Akko_Multi-modes_Keyboard-B-event-kbd"
THRESHOLD_MS = float(sys.argv[1]) if len(sys.argv) > 1 else 50
DURATION = float(sys.argv[2]) if len(sys.argv) > 2 else 60
FILTER_LETTERS = sys.argv[3].lower() if len(sys.argv) > 3 else "c"
NEAR_MISS_MS = 150  # log presses under this gap, for tuning

LETTERS = "abcdefghijklmnopqrstuvwxyz"
WATCH = {getattr(ec, "KEY_" + ch.upper()): ch for ch in LETTERS}
FILTER = {code for code, ch in WATCH.items() if ch in FILTER_LETTERS}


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
log(f"Filtering {dev.name}, keys [{''.join(sorted(WATCH[c] for c in FILTER))}], "
    f"threshold {THRESHOLD_MS} ms, watching a-z, "
    f"{'forever' if DURATION == 0 else f'{DURATION:.0f}s'}.")
end = time.time() + DURATION if DURATION else None
try:
    while end is None or time.time() < end:
        r, _, _ = select.select([dev], [], [], 0.5)
        if not r:
            continue
        for ev in dev.read():
            if ev.type == ec.EV_KEY and ev.code in WATCH:
                t = ev.timestamp()
                name = WATCH[ev.code]
                if ev.value == 1:
                    lu = last_up.get(ev.code)
                    gap = (t - lu) * 1000 if lu is not None else None
                    if gap is not None and gap < THRESHOLD_MS and ev.code in FILTER:
                        suppressing.add(ev.code)
                        dropped += 1
                        log(f"DROPPED {name} chatter: {gap:.1f} ms (total dropped: {dropped})")
                        continue
                    if gap is not None and gap < NEAR_MISS_MS:
                        tag = "passed " if ev.code in FILTER else "watched"
                        log(f"{tag} {name} fast press: {gap:.1f} ms")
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
