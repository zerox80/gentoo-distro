import 'package:material_ui/material_ui.dart';

import '../l10n/generated/app_localizations.dart';
import '../state/installer_state.dart';
import 'pages/account_page.dart';
import 'pages/disk_page.dart';
import 'pages/encryption_page.dart';
import 'pages/keyboard_page.dart';
import 'pages/language_page.dart';
import 'pages/progress_page.dart';
import 'pages/software_page.dart';
import 'pages/summary_page.dart';
import 'pages/timezone_page.dart';
import 'scope.dart';
import 'texts.dart';
import 'theme.dart';
import 'widgets/moon.dart';

/// The wizard: the list of steps beside the page, and Back and Next below it.
class Shell extends StatelessWidget {
  const Shell({super.key, this.animate = true, required this.onClose});

  /// The widest a page gets, however large the screen.
  static const pageWidth = 900.0;

  final bool animate;

  /// Closes the installer (the window has no title bar of its own).
  final VoidCallback onClose;

  Widget _page(WizardStep step) => switch (step) {
        WizardStep.language => const LanguagePage(),
        WizardStep.keyboard => const KeyboardPage(),
        WizardStep.timezone => const TimezonePage(),
        WizardStep.disk => const DiskPage(),
        WizardStep.encryption => const EncryptionPage(),
        WizardStep.software => const SoftwarePage(),
        WizardStep.account => const AccountPage(),
        WizardStep.summary => const SummaryPage(),
      };

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final installing = state.phase == Phase.installing;
    final page = installing
        // With "less motion" asked for, or a screen reader running, the slides
        // do not turn by themselves.
        ? ProgressPage(
            key: const ValueKey('progress'),
            autoAdvance: animate && !MediaQuery.of(context).disableAnimations &&
                !MediaQuery.of(context).accessibleNavigation)
        : KeyedSubtree(key: ValueKey(state.step), child: _page(state.step));
    return LayoutBuilder(builder: (context, constraints) {
          final wide = constraints.maxWidth >= 900;
          final content = Column(children: [
            if (!wide) _TopSteps(state: state, onClose: onClose),
            Expanded(
              child: Padding(
                // The window fills the screen; the page stays a readable
                // column in its middle.
                padding: EdgeInsets.fromLTRB(wide ? 40 : 22, wide ? 34 : 18, wide ? 40 : 22, 0),
                child: Align(
                  alignment: Alignment.topCenter,
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: Shell.pageWidth),
                    child: animate && !MediaQuery.of(context).disableAnimations
                        ? AnimatedSwitcher(
                            duration: const Duration(milliseconds: 220),
                            switchInCurve: Curves.easeOutCubic,
                            transitionBuilder: (child, animation) => FadeTransition(
                              opacity: animation,
                              child: SlideTransition(
                                position: Tween(begin: const Offset(0.02, 0), end: Offset.zero).animate(animation),
                                child: child,
                              ),
                            ),
                            layoutBuilder: (current, previous) => Stack(children: [...previous, ?current]),
                            child: page,
                          )
                        : page,
                  ),
                ),
              ),
            ),
            if (!installing) _ButtonBar(state: state, padding: wide ? 40 : 22),
          ]);
          if (!wide) return content;
          return Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            _Sidebar(state: state),
            Expanded(
              child: Stack(children: [
                content,
                // In the corner, where GNOME puts a window's close button,
                // clear of the page (it keeps 40 points from the edges).
                if (!installing)
                  PositionedDirectional(top: 6, end: 6, child: CloseWindowButton(onClose: onClose)),
              ]),
            ),
          ]);
        });
  }
}

class _Sidebar extends StatelessWidget {
  const _Sidebar({required this.state});

  final InstallerState state;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final theme = Theme.of(context);
    final installing = state.phase == Phase.installing;
    // On a short screen the list scrolls rather than running out of room;
    // on a tall one the footer stays at the bottom.
    return Container(
      width: 252,
      color: palette.sidebar,
      child: LayoutBuilder(builder: (context, constraints) {
        return SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(18, 26, 18, 20),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight - 46),
            child: IntrinsicHeight(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [
                  const HazyMoon(size: 38),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(state.distroName, style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
                      if ((state.hello?.distroVersion ?? '').isNotEmpty)
                        Text(state.hello!.distroVersion,
                            style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
                    ]),
                  ),
                ]),
                const SizedBox(height: 26),
                for (final (i, step) in state.steps.indexed)
                  _StepTile(
                    number: i + 1,
                    count: state.steps.length + 1,
                    title: l.stepTitle(step),
                    current: !installing && step == state.step,
                    done: installing || state.steps.indexOf(step) < state.stepIndex,
                    enabled: !installing && state.reached(step) && step != state.step,
                    onTap: () => state.goTo(step),
                  ),
                _StepTile(
                  number: state.steps.length + 1,
                  count: state.steps.length + 1,
                  title: l.stepInstall,
                  current: installing,
                  done: false,
                  enabled: false,
                  onTap: null,
                ),
                const Spacer(),
                const SizedBox(height: 16),
                const TryLiveButton(),
                const SizedBox(height: 16),
                Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(Icons.shield_outlined, size: 16, color: palette.muted),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(l.sidebarSafe, style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
                  ),
                ]),
              ]),
            ),
          ),
        );
      }),
    );
  }
}

class _StepTile extends StatelessWidget {
  const _StepTile({
    required this.number,
    required this.count,
    required this.title,
    required this.current,
    required this.done,
    required this.enabled,
    required this.onTap,
  });

  final int number;
  final int count;
  final String title;
  final bool current;
  final bool done;
  final bool enabled;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final palette = Palette.of(context);
    final accent = theme.colorScheme.primary;
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Semantics(
        button: enabled,
        selected: current,
        // "Step 4 of 8: Disk, done": where the user is, as the circles show it.
        label: done
            ? AppLocalizations.of(context).a11yStepDone(number, count, title)
            : AppLocalizations.of(context).a11yStep(number, count, title),
        excludeSemantics: true,
        child: Material(
          color: current ? accent.withValues(alpha: 0.12) : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
          child: InkWell(
            borderRadius: BorderRadius.circular(10),
            onTap: enabled ? onTap : null,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
              child: Row(children: [
                AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  width: 26,
                  height: 26,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: done || current ? accent : Colors.transparent,
                    border: Border.all(color: done || current ? accent : palette.outline, width: 1.5),
                  ),
                  alignment: Alignment.center,
                  child: done
                      ? Icon(Icons.check_rounded, size: 16, color: theme.colorScheme.onPrimary)
                      : Text('$number',
                          style: theme.textTheme.labelMedium?.copyWith(
                            color: current ? theme.colorScheme.onPrimary : palette.muted,
                            fontWeight: FontWeight.w700,
                          )),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    title,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      fontWeight: current ? FontWeight.w700 : FontWeight.w500,
                      color: current || done ? null : palette.muted,
                    ),
                  ),
                ),
              ]),
            ),
          ),
        ),
      ),
    );
  }
}

/// On a narrow window the steps are a thin bar above the page.
class _TopSteps extends StatelessWidget {
  const _TopSteps({required this.state, required this.onClose});

  final InstallerState state;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final installing = state.phase == Phase.installing;
    final total = state.steps.length + 1;
    final index = installing ? total - 1 : state.stepIndex;
    return Container(
      color: palette.sidebar,
      padding: const EdgeInsets.fromLTRB(22, 14, 22, 12),
      child: Row(children: [
        const HazyMoon(size: 28),
        const SizedBox(width: 12),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(installing ? l.stepInstall : l.stepTitle(state.step),
                style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 6),
            ClipRRect(
              borderRadius: BorderRadius.circular(3),
              child: LinearProgressIndicator(value: (index + 1) / total, minHeight: 5, backgroundColor: palette.free),
            ),
          ]),
        ),
        const SizedBox(width: 12),
        Text('${index + 1} / $total', style: Theme.of(context).textTheme.labelMedium?.copyWith(color: palette.muted)),
        const SizedBox(width: 4),
        const TryLiveButton(compact: true),
        if (!installing) CloseWindowButton(onClose: onClose),
      ]),
    );
  }
}

class _ButtonBar extends StatelessWidget {
  const _ButtonBar({required this.state, required this.padding});

  final InstallerState state;
  final double padding;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final summary = state.step == WizardStep.summary;
    // Where the page is a form, Next stays pressable: pressing it shows what
    // is missing. That is the account page, and the encryption page once it
    // asks for a password. Elsewhere it waits for the page to be complete.
    final form = state.step == WizardStep.account || (state.step == WizardStep.encryption && state.encrypting);
    final enabled = form || state.canLeave(state.step);
    final danger = summary && state.erases;
    final label = summary ? (danger ? l.eraseAndInstallButton : l.installButton) : l.next;
    return Container(
      decoration: BoxDecoration(border: Border(top: BorderSide(color: palette.outline))),
      padding: EdgeInsets.fromLTRB(padding, 14, padding, 16),
      // The buttons line up with the page above them.
      alignment: Alignment.center,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: Shell.pageWidth),
        child: Row(children: [
        if (state.stepIndex > 0)
          OutlinedButton.icon(
            onPressed: state.back,
            icon: const Icon(Icons.arrow_back_rounded),
            label: Text(l.back),
          ),
        const Spacer(),
        FilledButton.icon(
          key: const ValueKey('next'),
          style: danger
              ? FilledButton.styleFrom(backgroundColor: palette.danger, foregroundColor: Colors.white)
              : null,
          onPressed: enabled ? state.next : null,
          icon: Icon(summary ? Icons.download_done_rounded : Icons.arrow_forward_rounded),
          iconAlignment: IconAlignment.end,
          label: Text(label),
        ),
        ]),
      ),
    );
  }
}

/// "Try the live system": the installer gets out of the way (it fills the
/// screen otherwise), keeping everything chosen so far; its launcher in the
/// dock brings it back. Also while it installs, which takes a while.
class TryLiveButton extends StatelessWidget {
  const TryLiveButton({super.key, this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final window = InstallerScope.windowOf(context);
    if (compact) {
      return IconButton(
        key: const ValueKey('try-live'),
        tooltip: '${l.tryLive}\n${l.tryLiveHint}',
        onPressed: window.minimize,
        icon: const Icon(Icons.desktop_windows_outlined),
      );
    }
    final palette = Palette.of(context);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      OutlinedButton.icon(
        key: const ValueKey('try-live'),
        onPressed: window.minimize,
        icon: const Icon(Icons.desktop_windows_outlined, size: 18),
        label: Text(l.tryLive, textAlign: TextAlign.center),
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(0, 40),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        ),
      ),
      const SizedBox(height: 6),
      Text(l.tryLiveHint,
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.bodySmall?.copyWith(color: palette.muted)),
    ]);
  }
}

/// The window's close button, drawn here because the window has no title
/// bar. Not while installing: the window cannot be closed then.
class CloseWindowButton extends StatelessWidget {
  const CloseWindowButton({super.key, required this.onClose});

  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      key: const ValueKey('close-window'),
      tooltip: AppLocalizations.of(context).close,
      onPressed: onClose,
      iconSize: 20,
      style: IconButton.styleFrom(minimumSize: const Size(34, 34), padding: const EdgeInsets.all(7)),
      icon: const Icon(Icons.close_rounded),
    );
  }
}
