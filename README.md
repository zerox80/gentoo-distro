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
| Live ISO build (`build/`) | Works: GNOME 50 on Wayland, Flatpak with Flathub, Firefox; 3.4 GB image |
| Boot test in QEMU (`scripts/test-qemu.sh`) | Passes on UEFI and legacy BIOS, as DVD and as USB stick |
| Installer safety rules (`installer/diskguard`) | Implemented as a library, 42 unit tests pass; not wired into an installer |
| CI workflow (`.github/workflows/build-iso.yml`) | Written, never run |
| Graphical installer (Calamares) | Not started |
| GDX Dock and scroll shim preinstalled | Not started |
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
- [GDX Dock](https://github.com/zerox80/gdx-dock) preinstalled and enabled.
- The [libinput scroll shim](https://github.com/zerox80/LD_PRELOAD-shim)
  preinstalled with a default scale of 0.4, plus a settings GUI.
- Secure Boot support.

## Layout

```
distro.conf             name, version, pinned Gentoo snapshot
build/Containerfile     the live system as cached container layers
build/portage/          package sets, USE flags, make.conf
build/rootfs-overlay/   files copied into the system as they are
build/build.sh          image -> squashfs -> hybrid ISO
installer/diskguard/    safety rules for the installer
installer/tests/        their tests
scripts/test-qemu.sh    boot test
```
