import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:oboro_installer/backend/model.dart';
import 'package:oboro_installer/ui/widgets/disk_bar.dart';

ScanResult laptop() =>
    ScanResult.fromJson((jsonDecode(File('test/fixtures/scan_laptop.json').readAsStringSync()) as Map).cast());

void main() {
  test('the fixture is the laptop the Python tests describe', () {
    final scan = laptop();
    expect(scan.disks.map((d) => d.path), ['/dev/nvme0n1', '/dev/sdb', '/dev/sdc']);
    expect(scan.disk('/dev/nvme0n1')!.choices.map((c) => c.key), ['free-space', 'whole-disk']);
    expect(scan.disk('/dev/sdc')!.selectable, isFalse);
  });

  test('a whole disk becomes an EFI partition and the system, filling the disk', () {
    final scan = laptop();
    final disk = scan.disk('/dev/nvme0n1')!;
    final after = previewSegments(disk, disk.choice('whole-disk')!, scan, uefi: true);
    expect(after.map((s) => s.kind), ['new-esp', 'new']);
    expect(after.first.size, scan.espBytes);
    expect(after.fold<int>(0, (a, s) => a + s.size), disk.size);
    expect(after.any((s) => s.kept), isFalse);
  });

  test('on BIOS the first partition is the small boot partition', () {
    final scan = laptop();
    final disk = scan.disk('/dev/sdb')!;
    final after = previewSegments(disk, disk.choice('isolated')!, scan, uefi: false);
    expect(after.first.kind, 'new-bios');
    expect(after.first.size, 1 << 20);
  });

  test('free space keeps every partition and fills only the largest gap', () {
    final scan = laptop();
    final disk = scan.disk('/dev/nvme0n1')!;
    final choice = disk.choice('free-space')!;
    final after = previewSegments(disk, choice, scan, uefi: true);
    final before = disk.segments.where((s) => s.kind == 'partition').map((s) => s.path).toList();
    final kept = after.where((s) => s.kept).map((s) => s.path).toList();
    expect(kept, before);
    final added = after.where((s) => s.kind == 'new').single;
    final largest = disk.segments.where((s) => s.kind == 'free').reduce((a, b) => a.size > b.size ? a : b);
    expect(added.start, largest.start);
    expect(added.size, largest.size, reason: 'the disk has an EFI partition, so no new one');
    expect(after.fold<int>(0, (a, s) => a + s.size), disk.segments.fold<int>(0, (a, s) => a + s.size));
  });

  test('replacing a partition changes that one only', () {
    final scan = laptop();
    final disk = scan.disk('/dev/nvme0n1')!;
    final json = {
      'key': 'replace:/dev/nvme0n1p3',
      'scenario': 'alongside',
      'root_partition': '/dev/nvme0n1p3',
      'erases_disk': false,
    };
    final after = previewSegments(disk, ChoiceInfo.fromJson(json), scan, uefi: true);
    final changed = after.where((s) => s.kind == 'new').single;
    expect(changed.path, '/dev/nvme0n1p3');
    expect(after.where((s) => s.kept).map((s) => s.path), isNot(contains('/dev/nvme0n1p3')));
    expect(after.length, disk.segments.length);
  });

  group('a smaller system', () {
    const gb = 1000000000;
    int total(List<Segment> s) => s.fold<int>(0, (a, b) => a + b.size);

    test('on a whole disk leaves the rest of it free', () {
      final scan = laptop();
      final disk = scan.disk('/dev/nvme0n1')!;
      final after = previewSegments(disk, disk.choice('whole-disk')!, scan, uefi: true, size: 100 * gb);
      expect(after.map((s) => s.kind), ['new-esp', 'new', 'free']);
      expect(after[0].size + after[1].size, 100 * gb);
      expect(after[2].start, 100 * gb);
      expect(total(after), disk.size);
    });

    test('on an external disk started by BIOS, too', () {
      final scan = laptop();
      final disk = scan.disk('/dev/sdb')!;
      final after = previewSegments(disk, disk.choice('isolated')!, scan, uefi: false, size: 64 * gb);
      expect(after.map((s) => s.kind), ['new-bios', 'new', 'free']);
      expect(after.first.size, 1 << 20);
      expect(total(after), disk.size);
    });

    test('in free space takes the start of the largest gap and leaves the rest of it', () {
      final scan = laptop();
      final disk = scan.disk('/dev/nvme0n1')!;
      final after = previewSegments(disk, disk.choice('free-space')!, scan, uefi: true, size: 40 * gb);
      final largest = disk.segments.where((s) => s.kind == 'free').reduce((a, b) => a.size > b.size ? a : b);
      final added = after.singleWhere((s) => s.kind == 'new');
      expect((added.start, added.size), (largest.start, 40 * gb));
      final rest = after[after.indexOf(added) + 1];
      expect((rest.kind, rest.start, rest.size), ('free', largest.start + 40 * gb, largest.size - 40 * gb));
      expect(after.where((s) => s.kept).length, disk.segments.where((s) => s.kind == 'partition').length);
      expect(total(after), total(disk.segments));
    });

    test('0, or more than there is, is all of it', () {
      final scan = laptop();
      final disk = scan.disk('/dev/nvme0n1')!;
      for (final size in [0, disk.size, disk.size * 2]) {
        final after = previewSegments(disk, disk.choice('whole-disk')!, scan, uefi: true, size: size);
        expect(after.map((s) => s.kind), ['new-esp', 'new'], reason: '$size');
      }
    });
  });

  group('next to what is on an external disk', () {
    ScanResult external() =>
        ScanResult.fromJson((jsonDecode(File('test/fixtures/scan_external.json').readAsStringSync()) as Map).cast());

    test('free space gets an EFI partition of its own first, the exFAT partition stays', () {
      final scan = external();
      final disk = scan.disk('/dev/sda')!;
      final choice = disk.choice('free-space')!;
      expect(choice.createsEsp, isTrue);
      final after = previewSegments(disk, choice, scan, uefi: true, size: 300 * 1000000000);
      expect(after.map((s) => s.kind), ['partition', 'new-esp', 'new', 'free']);
      expect(after.first.kept, isTrue);
      expect(after[1].size + after[2].size, 300 * 1000000000);
    });

    test('in place of a partition: an EFI partition and the system, between the same ends', () {
      final scan = external();
      final disk = scan.disk('/dev/sda')!;
      final after = previewSegments(disk, disk.choice('replace:/dev/sda1')!, scan, uefi: true);
      final old = disk.segments.firstWhere((s) => s.path == '/dev/sda1');
      expect(after.map((s) => s.kind), ['new-esp', 'new', 'free']);
      expect(after[0].start, old.start);
      expect(after[0].size, scan.espBytes);
      expect(after[1].start + after[1].size, old.start + old.size);
      expect(after[2], same(disk.segments[1]), reason: 'the free space stays free');
    });
  });

  test('values of the wrong type do not break the reading', () {
    final disk = DiskInfo.fromJson({'path': 3, 'size': 'big', 'segments': 'none', 'choices': [1, 'x', {}]});
    expect(disk.path, '3');
    expect(disk.size, 0);
    expect(disk.segments, isEmpty);
    expect(disk.choices.single.key, '');
    final scan = ScanResult.fromJson({'extras': {'driver': 'x'}});
    expect(scan.driver, isNull);
    expect(scan.extras, isEmpty);
  });

  test('making room shortens the partition and puts the new system behind it', () {
    final scan = ScanResult.fromJson(
        (jsonDecode(File('test/fixtures/scan_dualboot.json').readAsStringSync()) as Map).cast());
    final disk = scan.disk('/dev/sda')!;
    final choice = disk.choice('shrink:/dev/sda3')!;
    const gib = 1 << 30;
    final after = previewSegments(disk, choice, scan, uefi: true, share: 200 * gib);
    final windows = after.firstWhere((s) => s.path == '/dev/sda3');
    final fresh = after.firstWhere((s) => s.kind == 'new');
    expect(windows.size, 200 * gib);
    expect(windows.kept, isTrue);
    expect(fresh.start, windows.start + windows.size);
    expect(fresh.size, 200 * gib);
    expect(after.map((s) => s.path), contains('/dev/sda4'));      // recovery stays where it is
  });
}
