#!/bin/bash
# Runs inside the freshly installed system during a VM test: a passwordless
# user that is logged in automatically, so the self-test can inspect a session.
set -eu
useradd --create-home --groups wheel,audio,video --shell /bin/bash tester
passwd --delete tester >/dev/null
install -d /etc/gdm
printf '[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=tester\n' > /etc/gdm/custom.conf
install -d -o tester -g tester /home/tester/.config
echo yes > /home/tester/.config/gnome-initial-setup-done
chown tester:tester /home/tester/.config/gnome-initial-setup-done
