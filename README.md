# key-chatter-fix

A small Linux service that fixes **keyboard chatter**: a worn or dirty switch that registers one press as two, so typing `c` gives `cc`.

It works below X11 and Wayland, so the fix applies everywhere: every app, the login screen, and the TTY.

## What it does, and what it does not

This program reads raw keyboard input, which is what a keylogger does too. So here is exactly what it does with that input:

- **It does not store or send what you type.** Every key event goes straight to a virtual keyboard and is then forgotten. The script keeps only the time of the last release of each letter, in memory, to measure the gap.
- **No network.** The code makes no network connections. It imports only `os`, `select`, `sys`, `time` and `evdev`.
- **What it logs:** only when the *same letter* is pressed again within 150 ms of its own release, it logs that letter and the gap in milliseconds, for example `DROPPED c chatter: 18.0 ms`. Normal typing (different letters in a row) is never logged, so text cannot be rebuilt from the log.
- **Where the log goes:** the systemd journal on your own machine (`journalctl -u key-chatter-fix`). It is readable by root and members of the `adm` and `systemd-journal` groups.

The whole filter is about 80 lines in [`filter.py`](filter.py). Read it before installing.

## How it works

1. It opens the keyboard device (`/dev/input/by-id/...-event-kbd`) and takes an exclusive grab, so apps no longer read it directly.
2. It creates a virtual keyboard through `/dev/uinput` and forwards every event to it.
3. For the keys you choose, if the key goes down again less than the threshold (default 50 ms) after its last release, that press and its release are dropped. Chatter usually shows up as a gap of 5 to 40 ms, while a real fast double press like "access" takes about 50 ms or more.
4. All letters a-z are watched: fast re-presses are logged even for keys that are not filtered, so you can spot a switch that is starting to fail.

## Files

| File | Purpose |
|---|---|
| `filter.py` | The filter itself. |
| `measure.py` | Read-only tool to measure chatter gaps before choosing a threshold. It does not grab or block anything. |
| `key-chatter-fix.service` | systemd unit that runs the filter at boot. |
| `install.sh` | Copies the script to `/usr/local/lib/key-chatter-fix/` and enables the service. |

## Requirements

- Linux with `evdev` and `uinput` (any normal distro).
- Python 3 and `python3-evdev`:

```
sudo apt install python3-evdev
```

## Setup

### 1. Set your keyboard path

The device path is hard-coded for one keyboard. Find yours:

```
ls -l /dev/input/by-id/ | grep event-kbd
```

Change `PATH` at the top of `filter.py` and `measure.py` to match.

### 2. Measure (optional)

```
sudo python3 measure.py 30
```

Type the bad key in another window for 30 seconds. Gaps under about 40 ms are chatter.

### 3. Test the filter for 60 seconds

```
sudo python3 filter.py 50 60 c
```

Arguments: threshold in ms, run time in seconds (`0` = forever), letters to filter. It stops on its own when time is up, so the keyboard always comes back.

### 4. Install as a boot service

Edit the `ExecStart` line in `key-chatter-fix.service` to set your threshold and keys, then:

```
sudo ./install.sh
```

Re-run `install.sh` after any change to `filter.py` or the service file.

## Checking the logs

```
journalctl -u key-chatter-fix -f          # live
journalctl -u key-chatter-fix --since "2 days ago"
journalctl -u key-chatter-fix | grep -E 'DROPPED|passed|watched' | awk '{print $6, $7}' | sort | uniq -c | sort -rn
```

Log lines:

- `DROPPED c chatter: 18.0 ms`: chatter blocked on a filtered key.
- `passed  c fast press: 92.0 ms`: fast press on a filtered key, let through.
- `watched o fast press: 21.0 ms`: fast press on an unfiltered key. Gaps under 30 ms mean that key is chattering and should be added to the filter.

## Behavior notes

- If the keyboard is unplugged, or switched to wireless mode (which gives a different device path), the service waits and resumes when it comes back.
- If the script crashes, systemd restarts it after 3 seconds.
- Only one program can grab the keyboard at a time, so stop the service before running `filter.py` by hand.

## Uninstall

```
sudo systemctl disable --now key-chatter-fix
sudo rm /etc/systemd/system/key-chatter-fix.service
sudo rm -r /usr/local/lib/key-chatter-fix
sudo systemctl daemon-reload
```

## Real fix

Chatter is a hardware fault. Cleaning the switch (compressed air, isopropyl alcohol) or replacing it on a hot-swap board fixes the cause. This service is a workaround until then.
