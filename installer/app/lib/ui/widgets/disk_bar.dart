import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../../backend/model.dart';
import '../../l10n/generated/app_localizations.dart';
import '../texts.dart';
import '../theme.dart';

/// The disk after the installation, as the installer will lay it out
/// (oboro_installer/layout.py): a whole disk becomes an EFI system partition
/// and the system; an installation next to others takes the largest free
/// region, or the partition that was chosen. [size] is what the new system
/// takes of a whole disk or of the free region, everything of its own
/// together; 0 is all of it, and what it leaves stays free.
List<Segment> previewSegments(DiskInfo disk, ChoiceInfo choice, ScanResult scan,
    {required bool uefi, int share = 0, int size = 0}) {
  // The new system at the start of a region: its EFI system partition (or
  // BIOS boot partition) when it makes one, the system, and what it leaves.
  List<Segment> fill(int start, int length, {required String? first, required int firstSize}) {
    final taken = size > 0 && size < length ? size : length;
    final firstBytes = first == null ? 0 : math.min(firstSize, taken);
    return [
      if (first != null) Segment(kind: first, start: start, size: firstBytes),
      Segment(kind: 'new', start: start + firstBytes, size: math.max(0, taken - firstBytes)),
      if (taken < length) Segment(kind: 'free', start: start + taken, size: length - taken),
    ];
  }

  if (choice.shrinkPartition != null && choice.split != null) {
    // The partition keeps its start and gets shorter; the new system takes
    // what it gave up.
    final out = <Segment>[];
    for (final s in disk.segments) {
      if (s.kind == 'partition' && s.path == choice.shrinkPartition) {
        final keep = math.max(0, s.size - share);
        out.add(Segment(kind: s.kind, path: s.path, start: s.start, size: keep, fstype: s.fstype,
            label: s.label, role: s.role, mounted: s.mounted, kept: true));
        var start = s.start + keep;
        if (choice.createsEsp) {
          out.add(Segment(kind: 'new-esp', start: start, size: scan.espBytes));
          start += scan.espBytes;
        }
        out.add(Segment(kind: 'new', start: start, size: s.start + s.size - start));
      } else {
        out.add(s.kind == 'partition' ? s.keptCopy() : s);
      }
    }
    return out;
  }
  if (choice.erasesDisk) {
    return fill(0, disk.size, first: uefi ? 'new-esp' : 'new-bios', firstSize: uefi ? scan.espBytes : 1 << 20);
  }
  final out = <Segment>[];
  if (choice.rootPartition != null) {
    for (final s in disk.segments) {
      if (s.kind == 'partition' && s.path == choice.rootPartition) {
        // On a disk without an EFI system partition (an external one) a
        // small one is made in its place as well.
        if (choice.createsEsp) {
          final esp = math.min(scan.espBytes, s.size);
          out.add(Segment(kind: 'new-esp', start: s.start, size: esp));
          out.add(Segment(kind: 'new', start: s.start + esp, size: s.size - esp, path: s.path));
        } else {
          out.add(Segment(kind: 'new', start: s.start, size: s.size, path: s.path));
        }
      } else {
        out.add(s.kind == 'partition' ? s.keptCopy() : s);
      }
    }
    return out;
  }
  // Free space: the largest free region.
  Segment? largest;
  for (final s in disk.segments) {
    if (s.kind == 'free' && (largest == null || s.size > largest.size)) largest = s;
  }
  for (final s in disk.segments) {
    if (identical(s, largest)) {
      out.addAll(fill(s.start, s.size, first: choice.createsEsp ? 'new-esp' : null, firstSize: scan.espBytes));
    } else {
      out.add(s.kind == 'partition' ? s.keptCopy() : s);
    }
  }
  return out;
}

Color segmentColor(BuildContext context, Segment s) {
  final scheme = Theme.of(context).colorScheme;
  final palette = Palette.of(context);
  switch (s.kind) {
    case 'free':
      return palette.free;
    case 'new':
      return scheme.primary;
    case 'new-esp':
    case 'new-bios':
      return Color.lerp(scheme.primary, palette.glow, 0.55)!;
    case 'filesystem':
      return OboroColors.data;
  }
  return switch (s.role) {
    'esp' => OboroColors.esp,
    'msr' => OboroColors.msr,
    'windows' => OboroColors.windows,
    'bitlocker' => OboroColors.bitlocker,
    'recovery' => OboroColors.recovery,
    'linux' => OboroColors.linux,
    'swap' => OboroColors.linux.withValues(alpha: 0.6),
    'data' => OboroColors.data,
    _ => OboroColors.unknown,
  };
}

/// A disk drawn from its start to its end. Physical order stays left to
/// right in every language, as on the disk itself.
class DiskBar extends StatelessWidget {
  const DiskBar({
    super.key,
    required this.segments,
    required this.distro,
    this.height = 30,
    this.showLegend = true,
    this.animate = false,
  });

  final List<Segment> segments;
  final String distro;
  final double height;
  final bool showLegend;
  final bool animate;

  static const minWidth = 5.0;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final total = segments.fold<int>(0, (sum, s) => sum + s.size);
    // What a screen reader says for the picture: every piece from the start
    // of the disk to its end, and whether it stays or is new.
    final description = l.a11yDisk([
      for (final s in segments)
        if (s.size > 0)
          s.kept
              ? l.a11yPartKept(_label(l, s), l.size(s.size))
              : (s.kind.startsWith('new') ? l.a11yPartNew(_label(l, s), l.size(s.size)) : l.a11yPart(_label(l, s), l.size(s.size))),
    ].join(l.listSeparator));
    final motion = animate && !MediaQuery.of(context).disableAnimations;
    final bar = Directionality(
      textDirection: TextDirection.ltr,
      child: LayoutBuilder(builder: (context, constraints) {
        final widths = _widths(constraints.maxWidth, total);
        return ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: SizedBox(
            height: height,
            child: Row(children: [
              for (var i = 0; i < segments.length; i++)
                _SegmentBox(
                  segment: segments[i],
                  width: widths[i],
                  last: i == segments.length - 1,
                  animate: motion,
                  label: _label(l, segments[i]),
                ),
            ]),
          ),
        );
      }),
    );
    final described = Semantics(container: true, label: description, child: ExcludeSemantics(child: bar));
    if (!showLegend) return described;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      described,
      const SizedBox(height: 10),
      // The legend says what the description already said.
      ExcludeSemantics(child: Wrap(spacing: 14, runSpacing: 6, children: [
        for (final s in segments)
          if (s.size > 0)
            Row(mainAxisSize: MainAxisSize.min, children: [
              Container(
                width: 10,
                height: 10,
                decoration: BoxDecoration(
                  color: segmentColor(context, s),
                  borderRadius: BorderRadius.circular(3),
                  border: s.kind == 'free' ? Border.all(color: palette.outline) : null,
                ),
              ),
              const SizedBox(width: 6),
              if (s.kept) ...[
                Icon(Icons.lock_rounded, size: 12, color: palette.muted),
                const SizedBox(width: 3),
              ],
              Text(
                '${_label(l, s)} · ${l.size(s.size)}',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(color: palette.muted),
              ),
            ]),
      ])),
    ]);
  }

  String _label(AppLocalizations l, Segment s) {
    final name = switch (s.kind) {
      'new' => distro,
      'new-bios' => 'BIOS boot',
      _ => l.segmentName(s),
    };
    return s.path.isEmpty || s.kind == 'new' ? name : '$name (${ltr(s.path.split('/').last)})';
  }

  List<double> _widths(double available, int total) {
    if (total <= 0 || segments.isEmpty) return List.filled(segments.length, 0);
    final gaps = (segments.length - 1) * 2.0;
    final space = math.max(0.0, available - gaps);
    final raw = [for (final s in segments) space * s.size / total];
    // Tiny partitions (an MSR of 16 MB on a 1 TB disk) stay visible.
    final small = raw.where((w) => w < minWidth).length;
    final taken = small * minWidth;
    final rest = raw.where((w) => w >= minWidth).fold<double>(0, (a, b) => a + b);
    final scale = rest > 0 ? math.max(0.0, space - taken) / rest : 0.0;
    return [for (final w in raw) w < minWidth ? minWidth : w * scale];
  }
}

class _SegmentBox extends StatelessWidget {
  const _SegmentBox({
    required this.segment,
    required this.width,
    required this.last,
    required this.animate,
    required this.label,
  });

  final Segment segment;
  final double width;
  final bool last;
  final bool animate;
  final String label;

  @override
  Widget build(BuildContext context) {
    final color = segmentColor(context, segment);
    final isNew = segment.kind == 'new';
    Widget box = Container(
      width: width,
      decoration: BoxDecoration(
        color: color,
        gradient: isNew
            ? LinearGradient(colors: [color, Color.lerp(color, Palette.of(context).glow, 0.35)!])
            : null,
      ),
      alignment: Alignment.center,
      child: width > 34 && segment.kept
          ? Icon(Icons.lock_rounded, size: 14, color: Colors.white.withValues(alpha: 0.9))
          : (isNew && width > 60
              ? const Icon(Icons.auto_awesome_rounded, size: 15, color: Colors.white)
              : null),
    );
    if (animate && isNew) {
      box = TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: 1),
        duration: const Duration(milliseconds: 700),
        curve: Curves.easeOutCubic,
        builder: (context, t, child) => Align(
          alignment: Alignment.centerLeft,
          widthFactor: null,
          child: SizedBox(width: width, child: Opacity(opacity: 0.35 + 0.65 * t, child: child)),
        ),
        child: box,
      );
    }
    return Padding(
      padding: EdgeInsets.only(right: last ? 0 : 2),
      child: Tooltip(message: label, child: SizedBox(width: width, child: box)),
    );
  }
}
