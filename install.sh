#!/bin/sh
# Run with sudo. Re-run after editing filter.py to apply changes.
set -e
install -D -m 755 -o root -g root /home/z/chatter-fix/filter.py /usr/local/lib/key-chatter-fix/filter.py
install -m 644 -o root -g root /home/z/chatter-fix/key-chatter-fix.service /etc/systemd/system/key-chatter-fix.service
systemctl daemon-reload
systemctl enable key-chatter-fix.service
systemctl restart key-chatter-fix.service
systemctl status key-chatter-fix.service --no-pager
