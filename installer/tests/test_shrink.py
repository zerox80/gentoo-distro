"""Making room next to a system that fills its disk."""
import pytest

from oboro_installer.shrink import (
    GIB, MIB, ShrinkError, Split, btrfs_min_size, checked_share, ext_min_size, ntfs_min_size, split_for,
)

MIN_ROOT = 16 * GIB


@pytest.mark.parametrize("size, used, oboro", [
    (400, 120, 200),     # half each: Windows keeps more than it uses plus room to grow
    (1000, 300, 500),
    (256, 180, 40),      # Windows needs most of it: the new system gets what is left
    (60, 30, 20),
])
def test_the_proposal_is_half_each_as_long_as_the_old_system_keeps_room(size, used, oboro):
    split = split_for(size * GIB, used * GIB, MIN_ROOT)
    assert split.recommended == oboro * GIB
    keeps = split.keeps(split.recommended)
    assert keeps >= used * GIB + 10 * GIB


def test_the_old_system_keeps_what_it_uses_plus_a_fifth_or_ten_gib():
    split = split_for(400 * GIB, 120 * GIB, MIN_ROOT)
    assert split.keep_min == 144 * GIB and split.oboro_max == 256 * GIB
    small = split_for(100 * GIB, 20 * GIB, MIN_ROOT)
    assert small.keep_min == 30 * GIB            # ten GiB, more than a fifth of 20


def test_no_proposal_when_the_new_system_does_not_fit():
    assert split_for(256 * GIB, 230 * GIB, MIN_ROOT) is None
    assert split_for(60 * GIB, 36 * GIB, MIN_ROOT) is None     # 60 - 46 = 14 < 16


def test_the_share_picked_is_on_a_mib_boundary_and_within_the_limits():
    split = split_for(400 * GIB, 120 * GIB, MIN_ROOT)
    assert checked_share(split, 100 * GIB + 12345) == 100 * GIB
    with pytest.raises(ShrinkError, match="share-out-of-range"):
        checked_share(split, 300 * GIB)
    with pytest.raises(ShrinkError):
        checked_share(split, 8 * GIB)


NTFS_INFO = """ntfsresize v2022.10.3 (libntfs-3g)
Device name        : /dev/nvme0n1p3
NTFS volume version: 3.1
Cluster size       : 4096 bytes
Current volume size: 49392119296 bytes (49393 MB)
Current device size: 49392123904 bytes (49393 MB)
Checking for bad sectors ...
Checking filesystem consistency ...
100.00 percent completed
Accounting clusters ...
Space in use       : 21475 MB (43.5%)
Collecting resizing constraints ...
You might resize at 21474799616 bytes or 21475 MB (freeing 27918 MB).
Please make a test run using both the -n and -s options before real resizing!
"""


def test_ntfsresize_says_how_small_the_volume_can_be():
    assert ntfs_min_size(NTFS_INFO) == 21474799616


@pytest.mark.parametrize("text, code", [
    ("The NTFS partition is in an unsafe state. Please resume and shutdown Windows fully "
     "(no hibernation or fast restarting), or mount the volume read-only", "windows-hibernated"),
    ("Windows is hibernated, refused to mount.", "windows-hibernated"),
    ("Volume is scheduled for check.\nRun chkdsk /f and please try again", "ntfs-needs-check"),
    ("ERROR(22): Opening '/dev/sda1' as NTFS failed: Invalid argument", "ntfs-unreadable"),
])
def test_a_windows_that_was_not_shut_down_properly_is_not_touched(text, code):
    with pytest.raises(ShrinkError) as caught:
        ntfs_min_size(text)
    assert caught.value.code == code


def test_ext4_minimum_from_resize2fs_and_dumpe2fs():
    estimate = "resize2fs 1.47.4 (19-Oct-2026)\nEstimated minimum size of the filesystem: 3145728\n"
    header = "dumpe2fs 1.47.4\nFilesystem volume name:   gentoo\nBlock count:   52428800\nBlock size:   4096\n"
    assert ext_min_size(estimate, header) == 3145728 * 4096
    with pytest.raises(ShrinkError):
        ext_min_size("resize2fs: Bad magic number", header)


def test_btrfs_keeps_room_for_its_own_chunks():
    usage = "Overall:\n    Device size:\t\t 214748364800\n    Used:\t\t\t  53687091200\n"
    assert btrfs_min_size(usage) == 53687091200 + 5368709120 + 2 * GIB


def test_split_is_a_plain_record():
    assert Split(size=10, keep_min=4, oboro_min=1, oboro_max=6, recommended=5).keeps(5) == 5
    assert MIB == 1024**2
