# Oboro OS

<img width="1305" height="595" alt="image" src="https://github.com/user-attachments/assets/8b78cf9b-cdd7-40cf-8aa1-592ed631e2b8" />


A desktop distribution built on Gentoo: GNOME on Wayland, a graphical
installer, binary packages by default, and an installer that is not allowed to
harm a system that is already on the machine.

The name and version are set in [`distro.conf`](distro.conf) and nowhere else.

## Status

Early. The table says what exists and how far it has been verified.

| Part | State |
| --- | --- |
| Live ISO build (`build/`) | Works: GNOME 50 on Wayland, Flatpak with Flathub, Chromium |
| Boot test (`scripts/test-qemu.sh`) | Passes on UEFI and legacy BIOS, as DVD and as USB stick; checks session, sound, dock, pinned apps, Chromium and the applied scroll scale |
| GDX Dock and scroll shim (`overlay/`) | Preinstalled and checked by the boot test. The shim is loaded through GNOME Shell's `LD_PRELOAD`, which programs started from the desktop inherit, so it is loaded into those too |
| Scroll settings (`scroll/`) | Works in a VM with a mouse wheel: a slider moved in the window changes the scale the shim applies to the next wheel step. The touchpad and pointing stick sliders have never been tried with such a device. See below |
| Installer (`installer/`) | Installs on UEFI in three ways, each verified end to end in a VM: see below |
| Installer on legacy BIOS | Layout and rules are written and unit-tested, never run |
| Installer for `.deb` and `.rpm` files (`pkgtool/`) | Directly on the system: works in a VM for packages that fit; others are refused with the reason. See below |
| The same in a compatibility environment (Ubuntu or Fedora container) | Written and unit-tested against a stand-in for podman; **not yet run in a VM** |
| CI workflow (`.github/workflows/build-iso.yml`) | Written, never run |
| Publishing (`scripts/publish-iso.sh`, `publish/`, `website/`) | Works: 0.5 was published with it on a web server and downloaded again with the right checksum. The server setup ran in containers of four distributions, without the certificate step. See below |
| Updater (`updater/`) | Works in a VM: finds and installs updates, resumes after a power cut, restore points can be started and kept. See below |
| NVIDIA driver and media formats from the medium | Install and are checked in a VM; the driver has never driven a real card |

Everything has only been run in virtual machines, never on real hardware.

## Building and testing

Requirements: `podman`, and for the boot test `qemu-system-x86_64` with OVMF.
Nothing needs root.

```sh
build/build.sh            # ISO from the pinned Gentoo snapshot, into ./out
build/build.sh --latest   # ISO from today's Gentoo
scripts/test-qemu.sh         # boot the ISO headless, pass or fail
scripts/test-qemu.sh --gui   # boot the ISO in a window
scripts/test-qemu.sh --bios --usb   # legacy BIOS, ISO presented as a USB stick
scripts/test-install.sh isolated     # install unattended and verify (also: whole-disk, alongside)
scripts/try-installer.sh     # try the installer by hand against simulated disks
scripts/test-update.sh       # updater: power cut in mid-update, resume, restore point
scripts/test-pkg.sh          # .deb/.rpm installer: real packages from Debian and Fedora
scripts/test-pkg.sh --env    # the same in compatibility environments (Ubuntu, Fedora)
python3 -m pytest installer/tests updater/tests pkgtool/tests scroll/tests publish/tests
scripts/publish-iso.sh       # put the ISO and its download page on your web servers; see "Publishing"
```

Almost every package comes as a signed binary from the official Gentoo binary
package host; about a dozen are compiled. A first build takes roughly an hour
on a 14-core machine, mostly installing packages. Later builds reuse the cached
layers and only redo what changed: a rebuild after a change to our own files
takes roughly 15 to 20 minutes. The image is compressed with zstd level 6;
`SQUASHFS_LEVEL=15 build/build.sh` makes a release image a few percent smaller.
Do not set `JOBS` to anything but the default: it is part of the cache key, and
another value rebuilds every package.

The test VM only ever sees a disk image file under `out/test`. No script in
this repository writes to a physical disk.

## What is on the ISO

- **Desktop:** GNOME on Wayland with [GDX Dock](https://github.com/zerox80/gdx-dock)
  enabled for every user by default. It can be turned off in Extensions.
- **Scrolling:** the [libinput scroll shim](https://github.com/zerox80/LD_PRELOAD-shim)
  is loaded into GNOME Shell with a vertical scale of 0.4. "Scrolling" in the
  application menu changes that for one user: sliders for the vertical and the
  horizontal speed and for touchpad, mouse wheel and pointing stick, a switch
  that turns the adjustment off, and an area to try it in. A change applies
  while scrolling, without logging out; see below.
- **Sound:** PipeWire with WirePlumber, switched on for every user; programs
  written for PulseAudio talk to it too. The firmware that the sound chips of
  current Intel laptops need (SOF) is on the ISO, and so are ALSA's tools
  (`alsamixer`, `aplay -l`). The boot test gives its VM an Intel HD Audio card
  and checks that the desktop offers it as an output. A laptop's sound chip
  cannot be put into a VM: for one Meteor Lake machine the driver, firmware and
  profile it uses were compared file by file with the ISO, nothing more.
- **Applications:** Flatpak with Flathub and GNOME Software as the app store.
  Chromium is installed as a Flatpak, pinned to the dock and set as the default
  browser. Flatpak applications are whatever Flathub serves on the day of the
  build and update themselves afterwards.
- **Optional software on the medium.** The ISO carries a small repository of
  binary packages beside the live system, built by `build/build-extras.sh`
  from the list in [`installer/extras.json`](installer/extras.json). The
  installer adds them on request, without a network connection:
  - *Additional media formats*: H.264, H.265 and other patent-encumbered
    video formats for the built-in video player, and RAR archives. A checkbox,
    off by default.
  - *NVIDIA graphics driver*: offered, preselected, when an NVIDIA card is
    found. The series is chosen from the list of supported cards that NVIDIA
    ships with its driver: the current 595 series, or the 580 series for
    cards the current one has dropped (GeForce GTX 700 to 1000). The legacy
    series is pinned so an update cannot replace it. Cards older than that
    stay on the open-source driver.
- **Software from other distributions.** "Package Installer" opens `.deb` and
  `.rpm` files. podman and Distrobox are installed for the packages that only
  work in the system they were made for; see below.
- **Administration.** The user created by the installer is an administrator
  and confirms administrative actions with their own password. The root
  account is locked.
- **Packages of our own** live in [`overlay/`](overlay), a Portage repository
  named `oboro`. Each ebuild pins an upstream commit and its checksum.

The dock declares which GNOME Shell releases it supports. Its package carries
the same bound, so a GNOME upgrade is held back until the dock supports it.

## The installer

"Install Oboro OS" in the live session's dock opens a short disk wizard and
then [Calamares](https://calamares.io) for language, keyboard, time zone and
the user account. The wizard asks which disk, how to use it, and for the
confirmations that choice needs; it writes nothing. The installation itself
starts only after Calamares' own final confirmation.

Three ways of installing exist:

- **External disk.** The system and its boot loader go on that disk only. It
  also starts on other computers.
- **Whole internal disk.**
- **Next to what is there**, in unallocated space of a disk or in place of a
  partition the user picks. There is no resizing of existing partitions: space
  is freed beforehand, for Windows from inside Windows.

The installed system is a copy of the live system on btrfs (subvolumes `@`
and `@home`, zstd compression) with GRUB as boot loader.

The language and keyboard layout picked in Calamares need two corrections of
our own to reach the installed desktop:

- Calamares writes the X11 keyboard file with an empty `XkbVariant` option.
  systemd-localed rejects the file over it and reports no layout, and GNOME
  takes the login screen's layout from localed and copies it into a user's
  settings at the first login. The `oboro-keyboard` job removes such options,
  so the login screen and the desktop start on the layout that was picked.
- A desktop session starts through a login shell, which takes its language
  from `/etc/profile.env`. The installer runs `env-update` after the language
  is set, so that file carries it; the image build does the same for the live
  system.

### Safety rules

In none of these may a system that is already installed break unless the user
explicitly chose to erase it. The rules live in
[`installer/diskguard`](installer/diskguard) as pure functions, each with a
test, and [`installer/oboro_installer`](installer/oboro_installer) carries
them out.

1. **Nothing is erased by default.** Erasing a disk that holds data needs a
   confirmation naming that exact disk. Erasing a disk that holds Windows needs
   a second, separate confirmation, and so does erasing a disk whose EFI system
   partition may start a Windows on another disk. The confirmation is for the
   drive and not only for its name: if another drive has taken the name in the
   meantime (one unplugged, another plugged in), the installation is refused.
   The drive is recognised by its serial number, WWN, model and size; a drive
   that states neither a serial number nor a WWN is told apart by model and
   size only.
2. **Only the target disk is written.** Every other disk is switched to
   read-only at the block layer for the duration of the installation, so the
   kernel refuses the write whichever tool attempts it. The installer checks
   that the kernel reports the block before it partitions anything. A disk
   that the desktop has mounted is unmounted first; a disk in use by the
   system or by the live medium is never offered.
3. **An external disk is installed in isolated mode.** Its boot loader goes to
   its own EFI system partition, in the removable-media path, and no boot entry
   is written to the computer's firmware. The firmware variables are mounted
   read-only while installing. Unplug the disk and the computer is exactly
   what it was.
4. **The boot loader never goes to an EFI system partition on another disk.**
5. **A shared EFI system partition is never formatted, resized or deleted.**
   The installer adds its own directory. It does not touch `EFI/Microsoft` or
   the fallback loader `EFI/BOOT/BOOTX64.EFI`. The partition's files and the
   partition tables of the disks (the target's must be readable) are backed up
   before the first write, each run into a directory of its own, and kept in
   `/var/lib/oboro-installer/backup` of the installed system. After a failed
   installation they exist only in memory, in `/run/oboro-installer/backup`,
   and are gone at the next start.
6. **BitLocker volumes are never resized, formatted or replaced** in an
   installation next to Windows.
7. **With BitLocker present, the user confirms they have the recovery key**
   before anything that Windows could notice is changed.
8. **A BitLocker Windows is not chain-loaded from the boot menu.** Starting it
   through another boot loader changes the measured boot path and makes
   Windows ask for the recovery key. It is started from the firmware boot menu.
9. **Installing next to Windows on legacy BIOS is refused**, because it would
   overwrite the Windows boot code in the MBR.
10. **The result is checked before the installer reports success.** Every
    partition that was to be kept must have the same position, size, type and
    identifier as before, and after an isolated installation the firmware's
    boot entries must be unchanged.

### How this is tested

`scripts/test-install.sh` runs a real installation in a VM for each of the
three ways. The VM's internal disk is an image built by
`scripts/make-windows-disk.py`: an EFI system partition with Microsoft's boot
files, a Microsoft reserved partition, a volume that `blkid` identifies as
BitLocker, unallocated space and a recovery partition. After installing, and
again after booting the installed system next to it, the image is compared
with a snapshot taken before:

| Installation | Windows disk afterwards | Installed system |
| --- | --- | --- |
| External disk, with media formats and the current NVIDIA driver | every byte identical | boots on a VM with fresh firmware and no other disk |
| Whole second disk, with the 580 series NVIDIA driver | every byte identical | boots through its firmware entry |
| Next to Windows | partitions byte-identical, every existing ESP file identical, one new partition, new files only under `EFI/oboro` | boots through its firmware entry |

The unattended test runs the Calamares jobs that carry out the disk plan,
without the pages: disk, unpacking, extras, boot loader and the final check.
It does not run Calamares' own jobs for language, keyboard, user account and
display manager; it creates its test user with a script instead, and writes the
keyboard file exactly as Calamares' keyboard job leaves it for someone who
picked German. Our job that corrects that file does run, and the installed
system's self-test checks that systemd-localed reports the layout, that the
session starts with it, and that the session runs in the system's language.
Calamares' own jobs and the pages themselves have been clicked through by hand
in a VM, not by an automated test. The wizard's page logic is tested with real
GTK widgets where a display is available (`installer/tests/test_wizard.py`);
window mapping and transitions are not.

Only one installer session runs at a time: the launcher holds a lock in
`/run/oboro-installer` for the whole installation, and a second start only
shows a notice. A session that was killed leaves its mounts and write
protection in place; the next start undoes them. The wizard's messages are
kept in `/run/oboro-installer/wizard.log`.

Known limits:

- Whole-disk and external installations need a disk of at least 20 GiB.
  Installing next to what is there needs a GPT disk.
- The ISO is not signed for Secure Boot. Turning Secure Boot off on a machine
  with BitLocker makes Windows ask for the recovery key at its next start.
- Calamares' summary page does not list the disk plan; the wizard's last page
  does.
- Calamares' clock job stores the time in the computer's hardware clock as UTC,
  as Linux expects. Windows expects local time there. After installing next to
  Windows, Windows can show the wrong time until it synchronises its clock. It
  is fixed for good by setting the `RealTimeIsUniversal` value in Windows'
  registry, or by telling Linux to use local time (`timedatectl set-local-rtc 1`).
  The installer does not decide this for the user.
- No disk encryption and no manual partitioning yet.
- The NVIDIA driver is tested as far as a VM allows: it installs, its kernel
  module is built for the installed kernel, the open-source driver is kept
  from loading, and the system still boots. No NVIDIA card was involved. With
  Secure Boot on, its unsigned kernel module would not load.
- The live session itself always uses the open-source graphics driver.
- Microsoft's core fonts are not among the media extras: their licence does
  not allow shipping them on the ISO.
- The installer's own packages stay on the installed system; they are not
  removed after the installation.
- The simulated disk is not Windows. That a real Windows starts unharmed
  afterwards follows from the comparison above, but has not been observed.

## Updates

"Updates" in the application menu shows what is pending and installs it with
one click. The window only displays; the work is done by a system service, so
closing the window, logging out or restarting does not lose an update.

- **What is looked for.** System packages (Portage, with Gentoo's signed daily
  snapshot and its binary package host), Flatpak applications, and firmware
  that `fwupd` reports. Firmware is listed for information only and does not
  count as an update to install. A timer looks once a day; the app looks when
  it is opened.
- **How it is installed.** In four recorded phases: restore point, download,
  install, finish. Everything is downloaded before anything is installed. A
  package that fails is skipped and named at the end, also when emerge's
  summary cannot be read; Flatpak failures are named the same way. The others
  go on.
- **Carrying on after a power cut.** The phase is written to disk before it
  starts. If the machine is switched off in the middle, the service finds that
  note at the next start and redoes the phase. Packages that are already up to
  date are skipped and a package cut off half-way is installed again.
- **Restore points.** Before installing, the system subvolume is snapshotted.
  Each of the last three restore points has an entry in the boot menu under
  "Oboro OS restore points" and starts with the kernel it was taken with.
  Started that way, the app offers "Keep this state" (once per start), which
  makes the restore point the system again and sets the current one aside; it
  offers no updates then, those are installed from the normal system. A
  restore point is only kept once the download worked: an attempt that fails
  early leaves none behind. `/home` is a separate subvolume and is never
  rolled back.
- **Who may do it.** Administrators at the machine start it without a
  password; anyone else is asked for an administrator's.
- **Offline is not "up to date".** If the servers cannot be reached the app
  says so and keeps the last result.

`scripts/test-update.sh` checks this on an installed system in a VM. It
installs three test packages, offers an update for each, starts the update and
kills the VM while the second package is being installed. After switching on
again the update must finish without anyone starting it; then the restore
point is started from the boot menu, must show the system as it was before,
and is kept. With `--sync` it fetches Gentoo's current package information
instead and reports the real pending updates, and with `--sync-apply` it
installs them.

Known limits:

- Keeping a restore point swaps two subvolumes with two renames. A power cut
  between them leaves a machine that cannot start until the next keep builds
  `@` again from the restore point.
- Updates come straight from Gentoo. Nobody has tested a given day's set on
  Oboro OS before it is offered, and a dependency conflict upstream stops the
  update with a message instead of being resolved.
- A few packages have no ready-made build and are compiled on the machine.
- A restore point covers the system subvolume. It does not cover `/home`, the
  EFI system partition or Flatpak applications' data.
- A power cut while a core package is being replaced can leave a system that
  does not start. That is what the restore point in the boot menu is for; it
  has been tested with small packages, not by breaking a core one.
- Configuration files the user changed are left alone by Portage and not
  merged; the app does not mention them.
- No desktop notification yet when updates are found.

## Scroll speed

"Scrolling" in the application menu sets how far a movement on the touchpad
or a step of the mouse wheel scrolls. It is a window for the settings file of
the scroll shim, `~/.config/libinput-scroll-shim/settings.conf`: every change
is written to that file at once, and the shim, which sits inside GNOME Shell,
reads the file again while scrolling. So a slider is felt as soon as it is let
go, in the area beside the settings or in any other window.

- **Speed.** One slider for vertical and one for horizontal scrolling
  (`SCROLL_SCALE_Y`, `SCROLL_SCALE_X`). 1.00× is what the device reports; the
  system's default is 0.40× vertically and is marked on the slider.
- **Devices.** One slider each for touchpad, mouse wheel and pointing stick
  (`SCROLL_SCALE_FINGER`, `SCROLL_SCALE_WHEEL`, `SCROLL_SCALE_CONTINUOUS`).
  It is multiplied with the speed of the direction: 0.40× vertically and 0.50×
  for the wheel make a wheel step scroll 0.20× as far.
- **Off.** A switch passes scrolling through as the devices report it
  (`SCROLL_DISABLE`). Another one has the shim write every scroll movement to
  the system journal (`SCROLL_DEBUG`), for finding a problem.
- **Reset to Defaults** takes the shim's settings out of the file, and the
  file away if nothing else was in it. It can be undone for a few seconds.

The shim has a sixth scale, `SCROLL_SCALE`, for both directions at once. It
has no slider: the system's default sets the vertical scale, and a setting
for one direction always wins over the one for both, so on Oboro OS it could
never change vertical scrolling. A line for it in the file is left alone and
still counts for the horizontal direction until that has a value of its own.

The file can be edited by hand as before, for example `SCROLL_SCALE_Y=0.6` or
`SCROLL_DISABLE=1`, and the window follows while it is open. It rewrites the
line of the setting that was changed and nothing else: comments, blank lines
and settings it does not know stay where they are. A value outside a slider's
range (0.10× to 3.00×) is shown as it is and kept until that slider is moved;
a negative one, which reverses the direction, keeps its sign. The shim ignores
the whole file if it cannot read one line of it. The window then says so and
offers to turn the lines in question into comments.

### How this is tested

The unit tests (`scroll/tests`) cover what the file means and how it is
changed, with the shim's own rules for numbers, switches and precedence:
reading and writing back unchanged, comments and unknown settings kept,
values the shim would refuse, a missing file, reset and undo.

The window was tried by hand in a VM, first on the 0.4 ISO with the working
tree laid over it (`vm_overlay` in `scripts/vm.sh`), then on the 0.5 ISO as
built: started from the application menu, the logging switched on in the
window, and a wheel step sent to the VM after each change. The shim logged a
scale of 0.400 at first, 0.800 after the vertical slider was moved there,
0.775 with 1.55× vertically and 0.50× for the wheel, and nothing while the
adjustment was switched off. With an unreadable line in the file it went on
with the scale it had, and took the file's again once the window had turned
the line into a comment. Reset, undo and a file edited by hand were tried the
same way. A VM has no touchpad and no pointing stick: their sliders write
their settings like the others, but their effect has not been seen.

## Software from .deb and .rpm files

Opening a `.deb` or `.rpm` file starts "Package Installer". It shows what the
package is, what is known about where the file came from, and the two ways it
can be installed.

### Directly on Oboro OS

The package is installed into the system itself, as a package Portage knows
about: its files are recorded, it shows up in `emerge` like any other package,
and it can be removed completely, here or with `emerge --unmerge`. Nothing is
built; the files are unpacked as they are. This takes an administrator's
password.

Before that, the package is unpacked into a temporary directory and checked:

- It has to be built for this kind of machine.
- It must not replace a file that is already on the system. Portage enforces
  the same rule again while installing.
- Every program in it has to find the shared libraries it asks for: on this
  system, among a list of common libraries that can be added from Gentoo
  first, or in the package itself, where the program's loader looks for it:
  `/usr/lib64`, a folder the package names in `etc/ld.so.conf.d`, or the
  program's RUNPATH or RPATH. Debian's `/usr/lib/x86_64-linux-gnu` layout is
  refused and pointed to the environment, and so is a 64-bit library placed
  directly in `/usr/lib`.

The file is not trusted, so the unpacking itself is limited: it is stopped when
it would use more than 32 GiB or leave less than 1 GiB of the disk free, because
a few MiB of compressed data can hold far more than a disk. Closing the window
stops it, and whatever a killed analysis left in `/var/tmp` is removed at the
next one.

A package that fails a check is refused with the reason. It is not installed
half-working. Two things this way cannot do: the package's setup scripts are
not run, because they are written for Debian or Fedora, and Oboro OS cannot
update the program; a newer file has to be opened, which replaces the older
version.

### In a compatibility environment

A package the direct way has to refuse, or one that relies on its setup
scripts, is installed where it was made for: a small Ubuntu (for `.deb`) or
Fedora (for `.rpm`) system that is kept in the user's home folder as a
rootless container, made with Distrobox and podman. `apt` or `dnf` install the
package there together with everything it needs, and its setup scripts run.

- **The program appears like any other.** Its menu entry and icon are written
  to `~/.local/share`, its commands to `~/.local/bin`; each starts the program
  inside the environment. The home folder is shared, so documents and
  settings are where one expects them.
- **No administrator is needed and the system is not changed.** Everything
  lies in the home folder. A command or menu entry that already exists keeps
  its place; the window says which commands were left out for that reason. A
  menu entry or command you have edited or replaced is never overwritten or
  removed; the window lists what was left.
- **It is kept up to date.** A timer in the user's session updates each
  environment once a day with `apt` or `dnf`. A package that registers its
  publisher's package source in its setup script gets new versions this way;
  for any other, at least the libraries it uses are kept current.
- **It moves to newer bases by itself.** Every package file is kept. When a
  release of Oboro OS names a newer Ubuntu or Fedora in
  [`container.py`](pkgtool/oboro_pkg/container.py), the daily update makes a
  new environment, installs the kept files into it and removes the old one. A
  package the new one refuses stays where it works and is offered again a
  week later.
- **Nothing is left behind.** Removing a package removes its menu entry,
  icons and commands; removing the last one of an environment removes the
  environment and its image. An environment in which a program is still
  running stays until that program is closed; the daily update removes it
  afterwards. A failed installation is undone, so it cannot block the next one.

An environment is not a sandbox. A program in it can read and change the
user's files like any other program the user starts. It cannot change the
system. The first installation downloads a few hundred MB and takes some
minutes; an administrator can name other images in
`/etc/oboro-pkg/environments.json`.

### Where a file came from

Neither way can prove who made a package: a `.deb` file carries no signature,
and an `.rpm`'s could only be checked against a key that would have to be
trusted first. The window shows what can be known and lets the user check the
rest:

- the address the file was downloaded from, if the browser recorded it with
  the file;
- the file's SHA-256 checksum, with a field to paste the checksum its
  publisher gives (SHA-256, SHA-512, SHA-1 or MD5). From the first character
  typed until the comparison says they match, the install buttons are
  switched off, and they stay off if they differ;
- the file that gets installed is the one whose checksum was shown. Both ways
  refuse a file that changed in between.

What an environment adds to that: everything the package needs comes from
Ubuntu's or Fedora's signed package sources, not from the file.

### Limits

- Directly installed programs get no updates and their setup scripts do not
  run; the window offers the environment as the alternative.
- Only the libraries a program is linked against are checked for the direct
  way. A program that loads others later, or calls programs that are not
  installed, can still fail when it runs.
- A program in an environment starts a little slower, and the first one after
  switching the computer on has to start the environment, which takes a few
  seconds. Programs that need to change the system itself (drivers, system
  services) cannot work from an environment.
- With the proprietary NVIDIA driver, the environment is made with
  Distrobox's NVIDIA integration. That has never been run on a real card.
- The Updates window does not show the environments; their daily update runs
  on its own.
- Closing the Package Installer's window during an installation asks first.
  The installation goes on without the window and its result is not shown.
  That the tools keep running once the window is gone has not been confirmed
  in a VM.
- A package that also exists in Ubuntu or Fedora is replaced by their newer
  build at the next daily update, like any package there.

### How this is tested

`scripts/test-pkg.sh` checks the direct way on an installed system in a VM. It
fetches GNU hello as Debian and as Fedora ship it, installs the `.deb`, runs
it, installs the `.rpm` over it as the newer version, and removes it without a
trace. It also installs, updates and removes a small program with a menu
entry, and tries a package that would replace `/usr/bin/bash` and one whose
program needs a library that does not exist; both must be refused and leave
the system as it was.

`scripts/test-pkg.sh --env` checks the environments, as the test user and
without root. Debian's xterm, which the direct way refuses for a missing
library, is installed into Ubuntu 24.04. The test looks at its menu entry,
icon and command, runs it, and checks that its setup script registered it as
a terminal. GNU hello is installed beside it. The daily update is started the
way its timer starts it, with the environment stopped, and has to leave the
environment running when it ends. Then the base is switched to Ubuntu 26.04:
the next update has to move both programs and remove the old environment.
Fedora's hello goes into Fedora 45. Removing everything has to leave no
container, no image and no file. On the day of the test the daily update
replaced the file's xterm 388 with Ubuntu's own newer build, 390 on 24.04 and
407 after the move.

The window was clicked through by hand in a VM: a wrong and a right checksum,
installing xterm with its progress, starting it from the application menu,
the list of installed packages, and removing it there.

## Publishing

`scripts/publish-iso.sh` puts the ISO in `out/` on web servers of your own:
any machine that rsync reaches and that shows a directory on the web, and as
many of them as there are. For every server it

- checks the image against its `.sha256` and makes sure the server has room,
- uploads both files with rsync (an interrupted upload goes on where it
  stopped),
- asks the address the image has on the web and compares the length it
  announces,
- writes the download page ([`website/index.html`](website/index.html)) for
  what the server then holds: the new version on top, links to older ones
  below,
- and, with `--keep N` or `--replace`, removes the versions beyond the newest
  N, after the page links to the new one. Only files named like an image of
  this distribution are removed, whatever else is in the directory.

A server that fails does not keep the others from being served.

Started in a terminal without a command, the script shows a menu of
everything it can do, and asks before anything is removed. The commands are
there for doing the same without being asked:

```
scripts/publish-iso.sh publish          # publish on every server
scripts/publish-iso.sh --replace        # ... and keep only this version (--keep N: the newest N)
scripts/publish-iso.sh --dry-run        # say what would be done, change nothing
scripts/publish-iso.sh list             # what each server holds and how much room it has
scripts/publish-iso.sh check --full     # download the newest image from the web, compare its checksum
scripts/publish-iso.sh page             # write the page again from what the server holds
scripts/publish-iso.sh remove 0.4       # take a version off, write the page again
scripts/publish-iso.sh notice           # the legal notice the pages carry, and where it is kept
scripts/publish-iso.sh add NAME         # add a server; forget NAME, servers
scripts/publish-iso.sh setup NAME       # give a server nginx, the site and a certificate
scripts/publish-iso.sh domain NAME URL  # give a server another address on the web
```

`--server NAME` limits a command to one server, `--iso FILE` publishes another
image, `--limit KIB` slows the upload down.

The servers are not in the repository. They are in
`~/.config/oboro/publish.conf`, one section each; the first run on a machine
asks for one:

```
[main]
target = user@server.example:/srv/oboro-download/
url = https://dl.example.org
```

`target` is where rsync puts the site, a directory on this machine or on
another one: the page goes there, the images into `files` below it. `url` is
the address of that directory on the web. `ssh = ssh -p 2222` sets another
remote shell for rsync, `limit = 4000` an upload limit in KiB per second.

A legal notice, where the law asks the operator of a site for one (in
Germany: an Impressum), is not in the repository either. The text in
`~/.config/oboro/notice.txt` is put at the foot of every page behind a small
link, "Legal notice (Impressum)", which opens it as it was written, line by
line; `notice-NAME.txt` is for the server `NAME` alone. The
menu has an entry to type it in, and `scripts/publish-iso.sh page` puts a
change on the pages.

`setup` prepares a server that has nothing yet. It copies
[`website/setup-server.sh`](website/setup-server.sh) and
[`website/nginx-site.conf`](website/nginx-site.conf) there and runs the script
as root; sudo asks for its password in the terminal. The script installs nginx
and certbot where they are missing (with apt, dnf or apk), creates the
directory for the user who publishes, installs the site and gets a certificate
for an `https` address. The site limits how often one address may load the
page, and lets one address fetch two files at a time at a limited speed
(`--rate 8m`, as nginx writes it; `0` for no limit), so a download cannot take
the line from everything else the server does. Run again, it only brings the
speed up to date. The page is one static file that loads nothing from
elsewhere.

`domain` changes the address of a server and nothing else. The new name has
to point at the server already. The site is written for the new name and gets
a certificate for it, the old name's certificate is removed unless another
site uses it, the page is written with the new links, and only then does the
address change in the servers file. The images stay where they are and the
download speed stays as it was. If the certificate cannot be got, the site
goes on answering under the old name.

### How this is tested

The unit tests (`publish/tests`) cover the servers file, the versions and
which of them go, and the page. The command as a whole runs in them with the
real rsync against a directory that a web server inside the test shows:
publishing, `--keep` and `--replace` next to files that are not ours, a dry
run, a wrong checksum, a server without room, a server that fails, `page`,
`remove`, `list` and `check`, a legal notice, and the menu with the answers a
person would type.

Version 0.5 was published with it on one server, and `check --full`
downloaded the image from the web with the checksum of the one in `out/`.

`website/setup-server.sh` was run in fresh containers of Debian 12,
Ubuntu 24.04, Fedora and Alpine 3.20, without a certificate (`--no-tls`): it
installed nginx, the site answered from outside the container under its host
name only, the publishing user wrote into the directory without root, a
download kept to the speed that was set, and a second run changed that speed.
The change of a site's name ran in containers of Debian 12 and Alpine 3.20
with a stand-in for certbot that records what it is asked: the site answered
under the new name and no longer under the old one, kept its speed, the old
certificate was asked to be removed, and when the stand-in refused the new
certificate the site answered under the old name as before.

A container has no service manager, no SELinux and no public name, so three
things in the script have not been run as they are now: starting nginx
through systemd or OpenRC, marking the directory for SELinux, and getting a
certificate from the real certbot. An earlier version of the script did set
up the server that carried 0.5, with systemd and a certificate from certbot.

## Planned

- Disk encryption, and the disk plan on the installer's summary page.
- More hardware that needs a proprietary driver (for example Broadcom Wi-Fi).
- A package server of our own with tested snapshots, so that an update has
  been installed and booted in a VM before any user is offered it.
- A notification when updates are found.
- Secure Boot support.
- The compatibility environments in the Updates window, beside the system's
  own updates.

## Layout

```
distro.conf             name, version, pinned Gentoo snapshot
build/Containerfile     the live system as cached container layers
build/portage/          package sets, USE flags, make.conf
build/flatpak-apps      Flatpak applications installed into the image
build/build-extras.sh   optional software as binary packages for the ISO
build/install-sources.sh  our own files into the rootfs image, in one build step
installer/extras.json   what that optional software is
build/rootfs-overlay/   files copied into the system as they are
overlay/                Portage repository with our own packages
build/build.sh          image -> squashfs -> hybrid ISO
installer/diskguard/    safety rules for the installer
installer/oboro_installer/  partitioning, boot loader and final verification
installer/wizard/       disk wizard (GTK 4)
installer/calamares/    Calamares jobs and configuration
installer/tests/        unit tests
updater/oboro_updater/  the updater's service: looking, installing, restore points
updater/gui/            the "Updates" window (GTK 4)
updater/tests/          unit tests
pkgtool/oboro_pkg/      installer for .deb and .rpm files, directly or in a container
pkgtool/gui/            its window (GTK 4)
pkgtool/tests/          unit tests
scroll/oboro_scroll/    the scroll shim's settings file, and what the session gave the shim
scroll/gui/             the "Scrolling" window (GTK 4)
scroll/tests/           unit tests
scripts/test-qemu.sh    boot test
scripts/test-install.sh installation tests against a simulated Windows disk
scripts/try-installer.sh  the same VM with a window, for trying by hand
scripts/test-update.sh  updater tests on an installed system
scripts/test-pkg.sh     .deb/.rpm installer tests on an installed system
scripts/publish-iso.sh  publish the ISO on web servers of your own
publish/oboro_publish/  what that script runs: servers, versions, the page, rsync
publish/tests/          unit tests
website/                the download page, its nginx site and server setup
```
