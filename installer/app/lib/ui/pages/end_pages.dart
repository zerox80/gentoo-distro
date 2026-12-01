import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../backend/model.dart';
import '../../l10n/generated/app_localizations.dart';
import '../../state/installer_state.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/moon.dart';

/// A page with one message in the middle: loading, done, failed, refused.
class StatusPage extends StatelessWidget {
  const StatusPage({
    super.key,
    required this.icon,
    required this.title,
    required this.body,
    this.actions = const [],
    this.beforeActions,
    this.below,
    this.busy = false,
  });

  final Widget icon;
  final String title;
  final String body;
  final List<Widget> actions;

  /// What must be read before a button is pressed: it comes first, so that
  /// nobody reaches the buttons without passing it.
  final Widget? beforeActions;
  final Widget? below;
  final bool busy;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return SkyBackground(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(32),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 620),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              icon,
              const SizedBox(height: 22),
              Semantics(
                header: true,
                child: Text(title, textAlign: TextAlign.center, style: theme.textTheme.headlineMedium),
              ),
              const SizedBox(height: 10),
              Text(body,
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodyLarge?.copyWith(color: Palette.of(context).muted)),
              if (busy) ...[
                const SizedBox(height: 26),
                const SizedBox(width: 180, child: LinearProgressIndicator()),
              ],
              if (beforeActions != null) ...[const SizedBox(height: 24), beforeActions!],
              if (actions.isNotEmpty) ...[
                const SizedBox(height: 28),
                Wrap(spacing: 12, runSpacing: 12, alignment: WrapAlignment.center, children: actions),
              ],
              if (below != null) ...[const SizedBox(height: 24), below!],
            ]),
          ),
        ),
      ),
    );
  }
}

class LoadingPage extends StatelessWidget {
  const LoadingPage({super.key});

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return StatusPage(icon: const HazyMoon(size: 96), title: l.loadingTitle, body: l.loadingBody, busy: true);
  }
}

class AlreadyRunningPage extends StatelessWidget {
  const AlreadyRunningPage({super.key, required this.onClose});

  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return StatusPage(
      icon: const HazyMoon(size: 96),
      title: l.alreadyRunningTitle,
      body: l.alreadyRunningBody,
      actions: [FilledButton(onPressed: onClose, child: Text(l.close))],
    );
  }
}

class HelperFailedPage extends StatelessWidget {
  const HelperFailedPage({super.key, required this.onRetry, required this.onClose});

  final VoidCallback onRetry;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final state = InstallerScope.of(context);
    return StatusPage(
      icon: Icon(Icons.error_outline_rounded, size: 84, color: Palette.of(context).danger),
      title: l.helperFailedTitle,
      body: l.helperFailedBody,
      actions: [
        FilledButton(onPressed: onRetry, child: Text(l.retry)),
        OutlinedButton(onPressed: onClose, child: Text(l.close)),
      ],
      below: state.startError == null
          ? null
          : SelectableText('${state.startError}',
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Palette.of(context).muted)),
    );
  }
}

class DonePage extends StatelessWidget {
  const DonePage({super.key, required this.onClose});

  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    // An external disk, erased or not: it starts from the firmware's menu.
    final isolated = state.selectedChoice?.isolated == true;
    final secure = state.finished?.secureBoot;
    final steps = secure != null && SecureBootSteps.needed(secure, isolated: isolated)
        ? SecureBootSteps(result: secure, isolated: isolated, distro: state.distroName)
        : null;
    // Secure Boot off on UEFI: nothing to do now, but switched on one day, the
    // next start stops at "Verification failed". What to do then is said here,
    // or the person meets shim's blue screen with no idea what it wants.
    final off = steps == null && secure != null && !secure.enabled && !isolated && state.hello?.firmware == 'uefi'
        ? InfoBanner(
            key: const ValueKey('secure-boot-off'),
            text: l.secureBootOff(state.distroName, ltr(secure.keyFile)),
            icon: Icons.key_rounded,
          )
        : null;
    return StatusPage(
      icon: Stack(alignment: Alignment.bottomRight, children: [
        // Smaller when the steps for the first start follow, so that they
        // fit on a laptop's screen.
        HazyMoon(size: steps == null ? 104 : 72),
        Container(
          decoration: BoxDecoration(color: palette.card, shape: BoxShape.circle),
          padding: const EdgeInsets.all(2),
          child: Icon(Icons.check_circle_rounded, color: palette.success, size: steps == null ? 34 : 26),
        ),
      ]),
      title: l.doneTitle(state.distroName),
      body: isolated ? l.doneIsolatedBody : l.doneBody,
      // The code for the first start comes before "Shut Down Now": below it,
      // it was off the screen of a laptop, and whoever went on at once never
      // saw it, then had no code for MokManager.
      beforeActions: steps ?? off,
      actions: [
        FilledButton.icon(
          // With steps to read first, the keyboard and a screen reader start
          // at the top of the page, not at the button.
          autofocus: steps == null,
          // Off, not restarted: the installation medium can be taken out
          // once the computer is off, and nobody has to guess the moment
          // between restarting and the firmware starting from it again.
          onPressed: state.powerOff,
          icon: const Icon(Icons.power_settings_new_rounded),
          label: Text(l.shutDownNow),
        ),
        OutlinedButton(onPressed: onClose, child: Text(l.keepExploring)),
      ],
      below: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        if (state.tpmUnlocking) ...[
          InfoBanner(key: const ValueKey('done-tpm'), text: l.doneTpm, icon: Icons.memory_rounded),
          const SizedBox(height: 14),
        ],
        InfoBanner(text: l.doneVerified, kind: BannerKind.success, icon: Icons.verified_user_outlined),
      ]),
    );
  }
}

/// What the person at the computer does once, at the first start with Secure
/// Boot on: enrol the installed system's key in shim's MokManager. Its screens
/// are the firmware's, in English, so their labels are quoted as they appear.
class SecureBootSteps extends StatelessWidget {
  const SecureBootSteps({super.key, required this.result, required this.isolated, required this.distro});

  final SecureBootResult result;
  final bool isolated;
  final String distro;

  static bool needed(SecureBootResult result, {required bool isolated}) =>
      isolated || result.queued || result.fromDisk;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final palette = Palette.of(context);
    // The ESP by the name MokManager lists it under, where there are several.
    String withVolume(String text) =>
        result.volume.isEmpty ? text : '$text ${l.secureBootVolume(ltr(result.volume))}';
    // An external disk with Secure Boot on: on this computer the key waits
    // with the code (queued); elsewhere, or when it could not be asked for
    // here, it is enrolled from the disk.
    final elsewhere = withVolume(result.queued
        ? l.secureBootElsewhere(ltr(result.keyFile))
        : l.secureBootIsolated(ltr(result.keyFile)));
    if (isolated && !result.queued) {
      return InfoBanner(text: elsewhere, icon: Icons.key_rounded);
    }
    final steps = result.queued
        ? <Widget>[
            _Step(1, l.secureBootStepKey),
            _Step(2, l.secureBootStepEnroll),
            _Step(3, l.secureBootStepCode, below: _Code(result.code)),
            _Step(4, l.secureBootStepReboot),
          ]
        : <Widget>[
            _Step(1, withVolume(l.secureBootStepFromDisk(ltr(result.keyFile)))),
            _Step(2, l.secureBootStepConfirm),
          ];
    return Card(
      key: const ValueKey('secure-boot-steps'),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 18),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.key_rounded, color: theme.colorScheme.primary),
            const SizedBox(width: 10),
            Expanded(
              child: Semantics(header: true, child: Text(l.secureBootTitle, style: theme.textTheme.titleMedium)),
            ),
          ]),
          const SizedBox(height: 8),
          Text(result.queued ? l.secureBootQueued(distro) : l.secureBootFromDisk),
          const SizedBox(height: 12),
          ...steps,
          if (result.queued) ...[
            const SizedBox(height: 6),
            Text(l.secureBootMissed, style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
            const SizedBox(height: 12),
            InfoBanner(text: l.secureBootWriteDown, kind: BannerKind.warning, icon: Icons.edit_note_rounded),
          ],
          if (isolated) ...[
            const SizedBox(height: 12),
            InfoBanner(text: elsewhere, icon: Icons.usb_rounded),
          ],
        ]),
      ),
    );
  }
}

class _Step extends StatelessWidget {
  const _Step(this.number, this.text, {this.below});

  final int number;
  final String text;
  final Widget? below;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        ExcludeSemantics(
          child: Container(
            width: 26,
            height: 26,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: theme.colorScheme.primary.withValues(alpha: 0.14), shape: BoxShape.circle),
            child: Text('$number', style: theme.textTheme.labelLarge?.copyWith(color: theme.colorScheme.primary)),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Padding(padding: const EdgeInsets.only(top: 3), child: Text(text)),
            if (below != null) ...[const SizedBox(height: 8), below!],
          ]),
        ),
      ]),
    );
  }
}

/// The enrolment code, large, in two groups of four for reading it off the
/// screen; typed without the gap. A screen reader spells it digit by digit.
class _Code extends StatelessWidget {
  const _Code(this.code);

  final String code;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final style = theme.textTheme.headlineMedium?.copyWith(
      fontFamily: 'Adwaita Mono',
      fontWeight: FontWeight.w600,
      letterSpacing: 3,
      color: theme.colorScheme.primary,
    );
    final half = code.length ~/ 2;
    return Semantics(
      container: true,
      label: code.split('').join(' '),
      excludeSemantics: true,
      child: Directionality(
        textDirection: TextDirection.ltr,
        child: Container(
          key: const ValueKey('secure-boot-code'),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: theme.colorScheme.primary.withValues(alpha: 0.4)),
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Text(code.substring(0, half), style: style),
            const SizedBox(width: 18),
            Text(code.substring(half), style: style),
          ]),
        ),
      ),
    );
  }
}

class FailedPage extends StatefulWidget {
  const FailedPage({super.key, required this.onClose});

  final VoidCallback onClose;

  @override
  State<FailedPage> createState() => _FailedPageState();
}

class _FailedPageState extends State<FailedPage> {
  bool _log = false;

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final finished = state.finished;
    final helperGone = finished?.message == 'helper-gone';
    final message = helperGone ? l.failedHelperGone : (finished?.message ?? '');
    final mono = Theme.of(context).textTheme.bodySmall?.copyWith(fontFamily: 'Adwaita Mono', height: 1.4);
    return StatusPage(
      icon: Icon(Icons.report_gmailerrorred_rounded, size: 88, color: palette.danger),
      title: l.failedTitle,
      body: l.failedBody(l.phaseTitle(finished?.step ?? '')),
      actions: [
        if (state.logLines.isNotEmpty)
          OutlinedButton.icon(
            onPressed: () => setState(() => _log = !_log),
            icon: Icon(_log ? Icons.expand_less_rounded : Icons.expand_more_rounded),
            label: Text(_log ? l.hideLog : l.showLog),
          ),
        FilledButton(onPressed: widget.onClose, child: Text(l.close)),
      ],
      below: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Expanded(child: Text(l.failedDetails, style: Theme.of(context).textTheme.titleSmall)),
                IconButton(
                  tooltip: MaterialLocalizations.of(context).copyButtonLabel,
                  icon: const Icon(Icons.copy_rounded, size: 18),
                  onPressed: () => Clipboard.setData(ClipboardData(text: [message, ...state.logLines].join('\n'))),
                ),
              ]),
              const SizedBox(height: 6),
              Directionality(
                textDirection: TextDirection.ltr,
                child: SelectableText(message, style: mono),
              ),
            ]),
          ),
        ),
        if (_log) ...[
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Directionality(
                textDirection: TextDirection.ltr,
                child: SelectableText(state.logLines.join('\n'), style: mono),
              ),
            ),
          ),
        ],
        if (finished != null && finished.log.isNotEmpty) ...[
          const SizedBox(height: 10),
          Text(l.logPath(ltr(finished.log)),
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: palette.muted)),
        ],
      ]),
    );
  }
}

/// Which status page belongs to a phase, or null for the wizard's pages.
Widget? statusPageFor(Phase phase, {required VoidCallback onClose, required VoidCallback onRetry}) => switch (phase) {
      Phase.starting => const LoadingPage(),
      Phase.alreadyRunning => AlreadyRunningPage(onClose: onClose),
      Phase.helperFailed => HelperFailedPage(onRetry: onRetry, onClose: onClose),
      Phase.finished => DonePage(onClose: onClose),
      Phase.failed => FailedPage(onClose: onClose),
      Phase.wizard || Phase.installing => null,
    };
