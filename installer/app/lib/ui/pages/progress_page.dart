import 'dart:async';

import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/moon.dart';

class ProgressPage extends StatelessWidget {
  const ProgressPage({super.key, this.autoAdvance = true});

  /// Whether the slides move on by themselves (off in the tests).
  final bool autoAdvance;

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final theme = Theme.of(context);
    final progress = state.progress;
    final fraction = progress?.fraction ?? 0;
    final steps = progress?.steps ?? const ['prepare', 'copy', 'mount', 'configure', 'bootloader', 'verify', 'finish'];
    final current = progress?.step ?? 'prepare';
    final percent = NumberFormat.percentPattern(l.localeName).format(fraction);
    return ListView(padding: EdgeInsets.zero, children: [
      Row(children: [
        const HazyMoon(size: 56),
        const SizedBox(width: 18),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Semantics(header: true, child: Text(l.installingTitle(state.distroName), style: theme.textTheme.headlineMedium)),
            const SizedBox(height: 6),
            Text(l.installingSubtitle, style: theme.textTheme.bodyLarge?.copyWith(color: palette.muted)),
          ]),
        ),
      ]),
      const SizedBox(height: 28),
      Semantics(
        label: l.phaseTitle(current),
        value: percent,
        liveRegion: true,
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Expanded(child: Text(l.phaseTitle(current), style: theme.textTheme.titleMedium)),
            Text(percent, style: theme.textTheme.titleMedium?.copyWith(color: theme.colorScheme.primary)),
          ]),
          const SizedBox(height: 10),
          _GlowBar(value: fraction),
          const SizedBox(height: 8),
          Text(l.timeLeft(state.secondsLeft), style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
        ]),
      ),
      const SizedBox(height: 24),
      _Slides(autoAdvance: autoAdvance),
      const SizedBox(height: 24),
      Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 6),
          child: Column(children: [
            for (final step in steps)
              _StepRow(
                title: l.phaseTitle(step),
                state: steps.indexOf(step) < steps.indexOf(current)
                    ? _RowState.done
                    : (step == current ? _RowState.running : _RowState.waiting),
              ),
          ]),
        ),
      ),
    ]);
  }
}

class _GlowBar extends StatelessWidget {
  const _GlowBar({required this.value});

  final double value;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final palette = Palette.of(context);
    return Directionality(
      textDirection: Directionality.of(context),
      child: Container(
        height: 12,
        decoration: BoxDecoration(color: palette.free, borderRadius: BorderRadius.circular(6)),
        child: TweenAnimationBuilder<double>(
          tween: Tween(end: value.clamp(0, 1)),
          duration: const Duration(milliseconds: 600),
          curve: Curves.easeOutCubic,
          builder: (context, v, _) => FractionallySizedBox(
            alignment: AlignmentDirectional.centerStart,
            widthFactor: v,
            child: Container(
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(6),
                gradient: LinearGradient(colors: [scheme.primary, palette.glow]),
                boxShadow: [BoxShadow(color: scheme.primary.withValues(alpha: 0.35), blurRadius: 10)],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

enum _RowState { done, running, waiting }

class _StepRow extends StatelessWidget {
  const _StepRow({required this.title, required this.state});

  final String title;
  final _RowState state;

  @override
  Widget build(BuildContext context) {
    final palette = Palette.of(context);
    final theme = Theme.of(context);
    final leading = switch (state) {
      _RowState.done => Icon(Icons.check_circle_rounded, color: palette.success, size: 20),
      _RowState.running => SizedBox(
          width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.4, color: theme.colorScheme.primary)),
      _RowState.waiting => Icon(Icons.radio_button_unchecked_rounded, color: palette.outline, size: 20),
    };
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      child: Row(children: [
        SizedBox(width: 22, child: Center(child: leading)),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            title,
            style: theme.textTheme.bodyMedium?.copyWith(
              color: state == _RowState.waiting ? palette.muted : null,
              fontWeight: state == _RowState.running ? FontWeight.w600 : null,
            ),
          ),
        ),
      ]),
    );
  }
}

class _Slides extends StatefulWidget {
  const _Slides({required this.autoAdvance});

  final bool autoAdvance;

  @override
  State<_Slides> createState() => _SlidesState();
}

class _SlidesState extends State<_Slides> {
  final _controller = PageController();
  Timer? _timer;
  int _page = 0;

  late bool _playing = widget.autoAdvance;

  @override
  void initState() {
    super.initState();
    if (_playing) _start();
  }

  void _start() {
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 9), (_) {
      if (!mounted || !_controller.hasClients) return;
      _controller.animateToPage((_page + 1) % 5,
          duration: const Duration(milliseconds: 600), curve: Curves.easeInOutCubic);
    });
  }

  /// Slides that turn by themselves can be stopped: someone reading slowly,
  /// or with a magnifier, keeps the one they are on.
  void _toggle() {
    setState(() => _playing = !_playing);
    if (_playing) {
      _start();
    } else {
      _timer?.cancel();
      _timer = null;
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final scheme = Theme.of(context).colorScheme;
    final slides = [
      (Icons.space_dashboard_rounded, l.slideDockTitle, l.slideDockBody),
      (Icons.apps_rounded, l.slideFlathubTitle, l.slideFlathubBody),
      (Icons.inventory_2_rounded, l.slidePackagesTitle, l.slidePackagesBody),
      (Icons.restore_rounded, l.slideUpdatesTitle, l.slideUpdatesBody),
      (Icons.shield_moon_rounded, l.slideSafetyTitle, l.slideSafetyBody),
    ];
    return Container(
      height: 150,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(16),
        gradient: LinearGradient(
          begin: AlignmentDirectional.topStart,
          end: AlignmentDirectional.bottomEnd,
          colors: [scheme.primary.withValues(alpha: 0.16), palette.glow.withValues(alpha: 0.14)],
        ),
        border: Border.all(color: palette.outline),
      ),
      child: Column(children: [
        Expanded(
          child: PageView(
            controller: _controller,
            onPageChanged: (p) => setState(() => _page = p),
            children: [
              for (final (icon, title, body) in slides)
                Padding(
                  padding: const EdgeInsets.fromLTRB(22, 18, 22, 4),
                  child: Row(children: [
                    Container(
                      width: 56,
                      height: 56,
                      decoration: BoxDecoration(
                        color: scheme.primary.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(16),
                      ),
                      child: Icon(icon, size: 30, color: scheme.primary),
                    ),
                    const SizedBox(width: 18),
                    Expanded(
                      child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Text(title, style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: 4),
                        Text(body, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: palette.muted)),
                      ]),
                    ),
                  ]),
                ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsetsDirectional.only(start: 12, end: 4, bottom: 2),
          child: Row(children: [
            const Spacer(),
            for (var i = 0; i < slides.length; i++)
              AnimatedContainer(
                duration: const Duration(milliseconds: 250),
                margin: const EdgeInsets.symmetric(horizontal: 3),
                width: i == _page ? 18 : 6,
                height: 6,
                decoration: BoxDecoration(
                  color: i == _page ? scheme.primary : palette.outline,
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
            Expanded(
              child: Align(
                alignment: AlignmentDirectional.centerEnd,
                child: IconButton(
                  key: const ValueKey('slides-pause'),
                  visualDensity: VisualDensity.compact,
                  iconSize: 18,
                  tooltip: _playing ? l.slidesPause : l.slidesPlay,
                  icon: Icon(_playing ? Icons.pause_rounded : Icons.play_arrow_rounded, color: palette.muted),
                  onPressed: _toggle,
                ),
              ),
            ),
          ]),
        ),
      ]),
    );
  }
}
