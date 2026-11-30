import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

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
    this.below,
    this.busy = false,
  });

  final Widget icon;
  final String title;
  final String body;
  final List<Widget> actions;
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
    final isolated = state.selectedChoice?.scenario == 'isolated';
    return StatusPage(
      icon: Stack(alignment: Alignment.bottomRight, children: [
        const HazyMoon(size: 104),
        Container(
          decoration: BoxDecoration(color: palette.card, shape: BoxShape.circle),
          padding: const EdgeInsets.all(2),
          child: Icon(Icons.check_circle_rounded, color: palette.success, size: 34),
        ),
      ]),
      title: l.doneTitle(state.distroName),
      body: isolated ? l.doneIsolatedBody : l.doneBody,
      actions: [
        FilledButton.icon(
          autofocus: true,
          onPressed: state.reboot,
          icon: const Icon(Icons.restart_alt_rounded),
          label: Text(l.restartNow),
        ),
        OutlinedButton(onPressed: onClose, child: Text(l.keepExploring)),
      ],
      below: InfoBanner(text: l.doneVerified, kind: BannerKind.success, icon: Icons.verified_user_outlined),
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
