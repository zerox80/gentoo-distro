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

# What Calamares' keyboard job leaves behind for someone who picked German, to
# the letter, with the empty variant that systemd-localed rejects. The job
# that follows has to make a file of it that the installed system can read.
install -d /etc/X11/xorg.conf.d
cat > /etc/X11/xorg.conf.d/00-keyboard.conf <<'XORG'
# Read and parsed by systemd-localed. It's probably wise not to edit this file
# manually too freely.
Section "InputClass"
        Identifier "system-keyboard"
        MatchIsKeyboard "on"
        Option "XkbLayout" "de"
        Option "XkbVariant" ""
EndSection
XORG
