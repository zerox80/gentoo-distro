import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../../state/installer_state.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/disk_bar.dart';

class SummaryPage extends StatelessWidget {
  const SummaryPage({super.key});

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final catalog = state.catalog!;
    final scan = state.scan!;
    final disk = state.selectedDisk!;
    final choice = state.selectedChoice!;
    final language = catalog.language(state.locale);
    final zone = catalog.zone(state.timezone);
    final account = state.account;
    final untouched = choice.untouched;

    Widget row(String label, String value) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 5),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            SizedBox(
              width: 170,
              child: Text(label, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: palette.muted)),
            ),
            Expanded(child: Text(value, style: Theme.of(context).textTheme.bodyMedium)),
          ]),
        );

    Widget section(String title, WizardStep step, List<Widget> children) => Card(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(20, 14, 12, 16),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Row(children: [
                Expanded(child: Text(title, style: Theme.of(context).textTheme.titleMedium)),
                TextButton(onPressed: () => state.goTo(step), child: Text(l.change)),
              ]),
              ...children,
            ]),
          ),
        );

    final notes = [
      for (final n in state.verdict.blockers)
        if (!_coveredByTicks(n.code)) (n, true),
      for (final n in state.verdict.warnings) (n, false),
    ];

    return ListView(padding: EdgeInsets.zero, children: [
      PageHeader(title: l.summaryTitle, subtitle: l.summarySubtitle),
      section(l.summaryRegion, WizardStep.language, [
        row(l.summaryLanguage, language?.nativeTitle ?? state.locale),
        row(l.summaryKeyboard, [
          state.keyboardName,
          if (state.needsLatinCompanion) catalog.keyboard('us')?.name ?? 'English (US)',
          if (state.inputMethod case final engine?) l.engineName(engine),
        ].join(' + ')),
        row(l.summaryTimezone, zone == null ? state.timezone : (zone.zone == 'UTC' ? l.timezoneUtc : '${zone.city} · ${zone.countryName}')),
      ]),
      const SizedBox(height: 12),
      section(l.summaryAccount, WizardStep.account, [
        row(l.summaryUser, account.fullname.trim().isEmpty ? account.username : '${account.fullname.trim()} (${account.username})'),
        row(l.summaryComputer, ltr(account.hostname)),
        row(l.summaryAutologin, account.autologin && !state.autologinBlocked ? l.on : l.off),
      ]),
      const SizedBox(height: 12),
      section(l.summaryDisk, WizardStep.disk, [
        row(l.summaryDisk, '${l.diskName(disk)} · ${ltr(disk.path)}'),
        Padding(
          padding: const EdgeInsets.only(top: 4, bottom: 10),
          child: Text(l.choiceTitle(choice, disk, state.distroName),
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w600)),
        ),
        DiskBar(
          segments: previewSegments(disk, choice, scan,
              uefi: scan.firmware == 'uefi', share: state.share(choice), size: state.shownSize(choice)),
          distro: state.distroName,
          height: 24,
        ),
        // Secure Boot stays on; the person at the computer will be asked once.
        if (state.hello?.secureBoot == true && !choice.isolated) ...[
          const SizedBox(height: 10),
          row(l.summarySecureBoot, l.summarySecureBootOn(state.distroName)),
        ]
        // Off, on UEFI: said too, so that nobody wonders where the code went.
        else if (scan.firmware == 'uefi' && !choice.isolated) ...[
          const SizedBox(height: 10),
          row(l.summarySecureBoot, l.summarySecureBootOff(state.distroName)),
        ],
      ]),
      const SizedBox(height: 12),
      section(l.summaryEncryption, WizardStep.encryption, [
        row(l.summaryEncryption,
            !state.encrypting ? l.off : (state.tpmUnlocking ? l.summaryEncryptionTpm : l.summaryEncryptionOn)),
      ]),
      if (scan.extras.isNotEmpty) ...[
        const SizedBox(height: 12),
        section(l.summarySoftware, WizardStep.software, [
          row(
            l.summarySoftware,
            state.pickedExtras.isEmpty
                ? l.summaryNoSoftware
                : [for (final e in scan.extras) if (state.extras.contains(e.key)) l.extraTitle(e)].join(l.listSeparator),
          ),
        ]),
      ],
      const SizedBox(height: 22),
      SectionLabel(l.untouchedTitle),
      Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          child: Column(children: [
            for (final item in untouched)
              ListTile(
                contentPadding: EdgeInsets.zero,
                dense: true,
                leading: Icon(Icons.verified_user_outlined, color: palette.success),
                title: Text(l.untouched(item, scan)),
              ),
            if (untouched.isEmpty)
              ListTile(
                contentPadding: EdgeInsets.zero,
                dense: true,
                leading: Icon(Icons.info_outline_rounded, color: palette.muted),
                title: Text(l.untouchedNothing),
              ),
          ]),
        ),
      ),
      if (state.confirmations.isNotEmpty) ...[
        const SizedBox(height: 22),
        SectionLabel(l.confirmTitle),
        Card(
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: Column(children: [
              for (final c in state.confirmations)
                CheckboxListTile(
                  key: ValueKey('confirm-${c.key}'),
                  value: state.ticked.contains(c.key),
                  onChanged: (on) => state.setTicked(c.key, on ?? false),
                  controlAffinity: ListTileControlAffinity.leading,
                  title: Text(l.confirmation(c, state)),
                  activeColor: palette.danger,
                ),
            ]),
          ),
        ),
      ],
      if (notes.isNotEmpty) ...[
        const SizedBox(height: 22),
        SectionLabel(l.notesTitle),
        for (final (note, blocking) in notes) ...[
          InfoBanner(text: l.note(note, state.distroName), kind: blocking ? BannerKind.danger : BannerKind.warning),
          const SizedBox(height: 8),
        ],
      ],
      if (state.settingsProblems.isNotEmpty) ...[
        const SizedBox(height: 14),
        InfoBanner(
          kind: BannerKind.danger,
          text: l.settingsNeedAttention(l.stepTitle(stepOfProblem(state.settingsProblems.first))),
        ),
      ],
      const SizedBox(height: 8),
    ]);
  }

  /// Blockers that only say "tick the box above" are shown by the box itself.
  static bool _coveredByTicks(String code) => const {
        'erase-not-confirmed',
        'windows-would-be-destroyed',
        'bitlocker-key-unconfirmed',
        'windows-boot-at-risk',
      }.contains(code);
}
