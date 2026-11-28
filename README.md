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
| Boot test in QEMU (`scripts/test-qemu.sh`) | Passes on UEFI and legacy BIOS, as DVD and as USB stick; checks session, dock, pinned apps, Chromium and the applied scroll scale |
| Installer safety rules (`installer/diskguard`) | Implemented as a library, 42 unit tests pass; not wired into an installer |
| CI workflow (`.github/workflows/build-iso.yml`) | Written, never run |
| Graphical installer (Calamares) | Not started |
| GDX Dock and scroll shim (`overlay/`) | Preinstalled and checked by the boot test; no settings GUI for the shim yet |
| Proprietary driver detection | Not started |

The live session has only been booted in a virtual machine, never on real
hardware. The ISO cannot install anything yet.

## Building and testing

Requirements: `podman`, and for the boot test `qemu-system-x86_64` with OVMF.
Nothing needs root.

```sh
build/build.sh            # ISO from the pinned Gentoo snapshot, into ./out
build/build.sh --latest   # ISO from today's Gentoo
scripts/test-qemu.sh         # boot the ISO headless, pass or fail
scripts/test-qemu.sh --gui   # boot the ISO in a window
scripts/test-qemu.sh --bios --usb   # legacy BIOS, ISO presented as a USB stick
python3 -m pytest installer/tests
```

Almost every package comes as a signed binary from the official Gentoo binary
package host; about a dozen are compiled. A first build takes roughly an hour
on a 14-core machine, mostly installing packages. Later builds reuse the cached
layers and only redo what changed.

The test VM only ever sees a disk image file under `out/test`. No script in
this repository writes to a physical disk.

## What is on the ISO

- **Desktop:** GNOME on Wayland with [GDX Dock](https://github.com/zerox80/gdx-dock)
  enabled for every user by default. It can be turned off in Extensions.
- **Scrolling:** the [libinput scroll shim](https://github.com/zerox80/LD_PRELOAD-shim)
  is loaded into GNOME Shell with a vertical scale of 0.4. A user changes it in
  `~/.config/libinput-scroll-shim/settings.conf`, for example `SCROLL_SCALE_Y=0.6`
  or `SCROLL_DISABLE=1`; the change applies while scrolling, without logging out.
- **Applications:** Flatpak with Flathub and GNOME Software as the app store.
  Chromium is installed as a Flatpak, pinned to the dock and set as the default
  browser. Flatpak applications are whatever Flathub serves on the day of the
  build and update themselves afterwards.
- **Packages of our own** live in [`overlay/`](overlay), a Portage repository
  named `oboro`. Each ebuild pins an upstream commit and its checksum.

The dock declares which GNOME Shell releases it supports. Its package carries
the same bound, so a GNOME upgrade is held back until the dock supports it.

## Installer safety rules

The installer must work for every case: a whole disk, dual boot next to
Windows, a second internal disk, an external SSD. In none of them may a system
that is already installed break unless the user explicitly chose to erase it.
These are the rules. They live in [`installer/diskguard`](installer/diskguard)
as pure functions and each one has a test.

1. **Nothing is erased by default.** Erasing a disk that holds data needs a
   confirmation naming that exact disk. Erasing a disk that holds Windows needs
   a second, separate confirmation.
2. **Only the target disk is written.** Every other disk is switched to
   read-only at the block layer for the duration of the installation, so the
   kernel refuses the write whichever tool attempts it.
3. **An external disk is installed in isolated mode.** Its boot loader goes to
   its own EFI system partition, in the removable-media path, and no boot entry
   is written to the computer's firmware. The firmware variables are mounted
   read-only while installing. Unplug the disk and the computer is exactly
   what it was.
4. **The boot loader never goes to an EFI system partition on another disk.**
5. **A shared EFI system partition is never formatted, resized or deleted.**
   The installer adds its own directory. It does not touch `EFI/Microsoft` or
   the fallback loader `EFI/BOOT/BOOTX64.EFI`. The partition's files and every
   disk's partition table are backed up before the first write.
6. **BitLocker volumes are never resized, formatted or replaced** in a dual
   boot installation. Shrinking one has to be done from Windows.
7. **With BitLocker present, the user confirms they have the recovery key**
   before anything that Windows could notice is changed.
8. **A BitLocker Windows is not chain-loaded from the boot menu.** Starting it
   through another boot loader changes the measured boot path and makes
   Windows ask for the recovery key. It is started from the firmware boot menu.
9. **Dual boot next to Windows on legacy BIOS is refused**, because it would
   overwrite the Windows boot code in the MBR.

The rules are not wired into an installer yet. That happens together with the
Calamares integration, where each rule also gets an end-to-end test in a VM
with a simulated Windows and BitLocker disk layout.

One limitation to know about today: the ISO is not signed for Secure Boot.
Turning Secure Boot off on a machine with BitLocker makes Windows ask for the
recovery key at its next start.

## Planned

- Calamares as the graphical installer, with language, keyboard and time zone
  selection. English is the default system language.
- A checkbox in the installer for proprietary multimedia components.
- Proprietary drivers installed automatically when matching hardware is found.
- A settings GUI for the scroll shim.
- A graphical updater: shows pending system, Flatpak and firmware updates,
  installs them with one click through a background service, and resumes an
  interrupted update after a power-off. A file system snapshot is taken before
  each update so a broken one can be rolled back.
- Secure Boot support.

## Layout

```
distro.conf             name, version, pinned Gentoo snapshot
build/Containerfile     the live system as cached container layers
build/portage/          package sets, USE flags, make.conf
build/flatpak-apps      Flatpak applications installed into the image
build/rootfs-overlay/   files copied into the system as they are
overlay/                Portage repository with our own packages
build/build.sh          image -> squashfs -> hybrid ISO
installer/diskguard/    safety rules for the installer
installer/tests/        their tests
scripts/test-qemu.sh    boot test
```
