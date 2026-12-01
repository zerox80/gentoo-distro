import 'package:material_ui/material_ui.dart';

import '../../backend/model.dart';
import '../../l10n/generated/app_localizations.dart';
import '../../state/installer_state.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/disk_bar.dart';

class DiskPage extends StatelessWidget {
  const DiskPage({super.key});

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final scan = state.scan!;
    final any = scan.disks.any((d) => d.selectable);
    return ListView(padding: EdgeInsets.zero, children: [
      PageHeader(title: l.diskTitle, subtitle: l.diskSubtitle(state.distroName)),
      if (!any) ...[
        _NoDisk(state: state),
        const SizedBox(height: 18),
      ],
      for (final disk in scan.disks) ...[
        _DiskCard(disk: disk, state: state),
        const SizedBox(height: 12),
      ],
      if (state.selectedDisk case final disk?) ...[
        const SizedBox(height: 10),
        SectionLabel(l.methodTitle),
        for (final choice in disk.choices) ...[
          _ChoiceCard(disk: disk, choice: choice, state: state),
          const SizedBox(height: 10),
        ],
        for (final (partition, code) in disk.shrinkBlocked) ...[
          InfoBanner(text: l.shrinkBlocked(partition, code, state.distroName), icon: Icons.info_outline_rounded),
          const SizedBox(height: 10),
        ],
        if (_needsRoom(disk, scan, state)) ...[
          InfoBanner(text: l.makeRoomHint(l.size(scan.minRootBytes)), icon: Icons.tips_and_updates_outlined),
          const SizedBox(height: 10),
        ],
      ],
    ]);
  }

  /// Windows on a GPT disk without enough free space next to it: say how to
  /// make room, since the installer never shrinks a partition itself.
  bool _needsRoom(DiskInfo disk, ScanResult scan, InstallerState state) =>
      !disk.external &&
      disk.hasWindows &&
      disk.table == 'gpt' &&
      scan.firmware == 'uefi' &&
      disk.choice('free-space') == null &&
      !disk.choices.any((c) => c.rootPartition != null || c.split != null);
}

class _NoDisk extends StatelessWidget {
  const _NoDisk({required this.state});

  final InstallerState state;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(l.diskNoneTitle, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 6),
          Text(l.diskNoneBody(state.distroName, l.size(state.scan!.minDiskBytes))),
          const SizedBox(height: 14),
          OutlinedButton.icon(
            onPressed: state.rescan,
            icon: const Icon(Icons.refresh_rounded),
            label: Text(l.diskRescan),
          ),
        ]),
      ),
    );
  }
}

class _DiskCard extends StatelessWidget {
  const _DiskCard({required this.disk, required this.state});

  final DiskInfo disk;
  final InstallerState state;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final selected = state.diskPath == disk.path;
    final icon = disk.external
        ? (disk.transport == 'usb' ? Icons.usb_rounded : Icons.save_alt_rounded)
        : (disk.transport == 'nvme' ? Icons.memory_rounded : Icons.storage_rounded);
    return ChoiceCard(
      selected: selected,
      enabled: disk.selectable,
      onTap: () => state.selectDisk(disk.path),
      icon: icon,
      title: l.diskName(disk),
      subtitle: [ltr(disk.path), ...l.diskFacts(disk, state.scan!.minDiskBytes)].join(' · '),
      // The live medium's own partitions (a few megabytes of boot images)
      // would only confuse.
      child: disk.segments.isEmpty || disk.liveMedium
          ? null
          : DiskBar(segments: disk.segments, distro: state.distroName, height: 22, showLegend: selected),
    );
  }
}

class _ChoiceCard extends StatelessWidget {
  const _ChoiceCard({required this.disk, required this.choice, required this.state});

  final DiskInfo disk;
  final ChoiceInfo choice;
  final InstallerState state;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final selected = state.choiceKey == choice.key;
    final destructive = choice.erasesDisk && disk.hasData || choice.rootPartition != null;
    final icon = switch (choice.key) {
      'isolated' => Icons.usb_rounded,
      'free-space' => Icons.splitscreen_rounded,
      _ when choice.split != null => Icons.vertical_split_rounded,
      _ => choice.rootPartition != null
          ? Icons.swap_horiz_rounded
          : (disk.hasData ? Icons.delete_sweep_rounded : Icons.check_box_outline_blank_rounded),
    };
    final palette = Palette.of(context);
    return ChoiceCard(
      selected: selected,
      onTap: () => state.selectChoice(choice.key),
      icon: icon,
      danger: destructive,
      badge: disk.recommended == choice.key ? l.recommended : null,
      title: l.choiceTitle(choice, disk, state.distroName),
      subtitle: l.choiceDetail(choice, disk, state.distroName),
      child: !selected
          ? null
          : Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(l.diskNow, style: Theme.of(context).textTheme.labelMedium?.copyWith(color: palette.muted)),
              const SizedBox(height: 6),
              DiskBar(segments: disk.segments, distro: state.distroName, height: 20, showLegend: false),
              const SizedBox(height: 12),
              Text(l.diskAfter, style: Theme.of(context).textTheme.labelMedium?.copyWith(color: palette.muted)),
              const SizedBox(height: 6),
              DiskBar(
                key: ValueKey('after-${choice.key}'),
                segments: previewSegments(disk, choice, state.scan!,
                    uefi: state.scan!.firmware == 'uefi', share: state.share(choice), size: state.shownSize(choice)),
                distro: state.distroName,
                height: 26,
                animate: choice.split == null,
              ),
              if (choice.split != null) ...[
                const SizedBox(height: 10),
                _ShareSlider(choice: choice),
              ],
              if (choice.size != null) ...[
                const SizedBox(height: 10),
                _SizeSlider(choice: choice),
              ],
            ]),
    );
  }
}


/// Where the line between the system that is there and the new one goes.
/// The slider moves that line as the bar above draws it: left to right, in
/// every language, as on the disk.
class _ShareSlider extends StatelessWidget {
  const _ShareSlider({required this.choice});

  final ChoiceInfo choice;

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final palette = Palette.of(context);
    const gb = 1000000000;
    final split = choice.split!;
    final name = l.shrinkName(choice);
    final share = state.share(choice);
    final keep = split.size - share;
    final keepMin = split.size - split.max;
    final keepMax = split.size - state.shareMin(choice);
    final steps = ((keepMax - keepMin) / gb).floor();
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Row(children: [
        Expanded(
          child: Text(l.shareKeep(name, l.size(keep)),
              style: theme.textTheme.titleSmall?.copyWith(color: OboroColors.windows)),
        ),
        Text(l.shareNew(state.distroName, l.size(share)),
            style: theme.textTheme.titleSmall?.copyWith(color: theme.colorScheme.primary)),
      ]),
      if (steps > 0)
        Directionality(
          textDirection: TextDirection.ltr,
          child: Semantics(
            label: l.shareSlider(name, state.distroName),
            child: Slider(
              key: const ValueKey('share-slider'),
              value: keep.toDouble().clamp(keepMin.toDouble(), keepMax.toDouble()),
              min: keepMin.toDouble(),
              max: keepMax.toDouble(),
              divisions: steps,
              label: '${l.shareKeep(name, l.size(keep))} · ${l.shareNew(state.distroName, l.size(share))}',
              semanticFormatterCallback: (_) =>
                  '${l.shareKeep(name, l.size(keep))}, ${l.shareNew(state.distroName, l.size(share))}',
              onChanged: (value) => state.setShare(choice, split.size - value.round()),
            ),
          ),
        ),
      Row(children: [
        Expanded(
          child: Text(l.shareSuggested(name), style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
        ),
        if (share != split.recommended.clamp(state.shareMin(choice), split.max))
          TextButton(onPressed: () => state.useRecommendedShare(choice), child: Text(l.shareUseSuggested)),
      ]),
    ]);
  }
}

/// How much of the disk, or of its free space, the new system takes. The
/// slider moves the end of the new system as the bar above draws it: left
/// to right, in every language; what it leaves stays free.
class _SizeSlider extends StatelessWidget {
  const _SizeSlider({required this.choice});

  final ChoiceInfo choice;

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final palette = Palette.of(context);
    const gb = 1000000000;
    final range = choice.size!;
    final size = state.systemSize(choice);
    final free = range.max - size;
    final steps = ((range.max - range.min) / gb).floor();
    final both = '${l.shareNew(state.distroName, l.size(size))} · ${l.sizeFree(l.size(free))}';
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Row(children: [
        Expanded(
          child: Text(l.shareNew(state.distroName, l.size(size)),
              style: theme.textTheme.titleSmall?.copyWith(color: theme.colorScheme.primary)),
        ),
        if (free > 0)
          Text(l.sizeFree(l.size(free)), style: theme.textTheme.titleSmall?.copyWith(color: palette.muted)),
      ]),
      if (steps > 0)
        Directionality(
          textDirection: TextDirection.ltr,
          child: Semantics(
            label: l.sizeSlider(state.distroName),
            child: Slider(
              key: const ValueKey('size-slider'),
              value: size.toDouble().clamp(range.min.toDouble(), range.max.toDouble()),
              min: range.min.toDouble(),
              max: range.max.toDouble(),
              divisions: steps,
              label: both,
              semanticFormatterCallback: (_) => both,
              onChanged: (value) => state.setSystemSize(choice, value.round()),
            ),
          ),
        ),
      Row(children: [
        Expanded(
          child: Text(l.sizeHint, style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
        ),
        if (!state.takesAll(choice))
          TextButton(
              key: const ValueKey('size-all'), onPressed: () => state.useAllSpace(choice), child: Text(l.sizeUseAll)),
      ]),
    ]);
  }
}
