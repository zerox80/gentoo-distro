import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../theme.dart';

/// The big title and the sentence under it that every page starts with.
class PageHeader extends StatelessWidget {
  const PageHeader({super.key, required this.title, this.subtitle, this.leading});

  final String title;
  final String? subtitle;
  final Widget? leading;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 22),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (leading != null) ...[leading!, const SizedBox(width: 16)],
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Semantics(header: true, child: Text(title, style: theme.textTheme.headlineMedium)),
            if (subtitle != null) ...[
              const SizedBox(height: 6),
              Text(subtitle!, style: theme.textTheme.bodyLarge?.copyWith(color: Palette.of(context).muted)),
            ],
          ]),
        ),
      ]),
    );
  }
}

/// A card the user picks, like a radio button with room for a description.
class ChoiceCard extends StatefulWidget {
  const ChoiceCard({
    super.key,
    required this.selected,
    required this.onTap,
    required this.title,
    this.subtitle,
    this.icon,
    this.trailing,
    this.child,
    this.enabled = true,
    this.danger = false,
    this.radio = true,
    this.badge,
  });

  /// A short word beside the title, such as "Recommended".
  final String? badge;
  final bool selected;
  final VoidCallback? onTap;
  final String title;
  final String? subtitle;
  final IconData? icon;
  final Widget? trailing;
  final Widget? child;
  final bool enabled;
  final bool danger;
  final bool radio;

  @override
  State<ChoiceCard> createState() => _ChoiceCardState();
}

class _ChoiceCardState extends State<ChoiceCard> {
  // Reached with the keyboard: drawn with a ring that does not depend on
  // colour alone, so that it shows in every theme and to people who do not
  // tell the accent colour apart.
  bool _focused = false;

  @override
  Widget build(BuildContext context) {
    final selected = widget.selected;
    final enabled = widget.enabled;
    final radio = widget.radio;
    final badge = widget.badge;
    final title = widget.title;
    final subtitle = widget.subtitle;
    final icon = widget.icon;
    final trailing = widget.trailing;
    final child = widget.child;
    final onTap = widget.onTap;
    final theme = Theme.of(context);
    final palette = Palette.of(context);
    final accent = widget.danger ? palette.danger : theme.colorScheme.primary;
    final border = selected || _focused ? accent : palette.outline;
    return Semantics(
      selected: selected,
      enabled: enabled,
      inMutuallyExclusiveGroup: radio,
      button: true,
      label: badge == null ? title : '$title, $badge',
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 160),
        decoration: BoxDecoration(
          color: selected ? Color.alphaBlend(accent.withValues(alpha: 0.07), palette.card) : palette.card,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: border, width: selected || _focused ? 2 : 1),
          boxShadow: _focused
              ? [BoxShadow(color: accent.withValues(alpha: 0.45), spreadRadius: 3, blurRadius: 0)]
              : null,
        ),
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: enabled ? onTap : null,
            onFocusChange: (focused) => setState(() => _focused = focused),
            child: Opacity(
              opacity: enabled ? 1 : 0.5,
              child: Padding(
                padding: EdgeInsets.all(selected || _focused ? 15 : 16),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    if (icon != null) ...[
                      Container(
                        width: 40,
                        height: 40,
                        decoration: BoxDecoration(
                          color: accent.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Icon(icon, color: accent, size: 22),
                      ),
                      const SizedBox(width: 14),
                    ],
                    Expanded(
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Wrap(spacing: 8, runSpacing: 4, crossAxisAlignment: WrapCrossAlignment.center, children: [
                          Text(title, style: theme.textTheme.titleMedium),
                          if (badge != null)
                            ExcludeSemantics(
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                decoration: BoxDecoration(
                                  color: palette.success.withValues(alpha: 0.15),
                                  borderRadius: BorderRadius.circular(20),
                                ),
                                child: Text(badge,
                                    style: theme.textTheme.labelSmall?.copyWith(
                                        color: palette.success, fontWeight: FontWeight.w600)),
                              ),
                            ),
                        ]),
                        if (subtitle != null) ...[
                          const SizedBox(height: 3),
                          Text(subtitle, style: theme.textTheme.bodyMedium?.copyWith(color: palette.muted)),
                        ],
                      ]),
                    ),
                    if (trailing != null) ...[const SizedBox(width: 12), trailing],
                    if (radio && trailing == null)
                      Padding(
                        padding: const EdgeInsetsDirectional.only(start: 12, top: 2),
                        child: Icon(
                          selected ? Icons.radio_button_checked_rounded : Icons.radio_button_unchecked_rounded,
                          color: selected ? accent : palette.muted,
                        ),
                      ),
                  ]),
                  if (child != null) ...[const SizedBox(height: 14), child],
                ]),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

enum BannerKind { info, warning, danger, success }

class InfoBanner extends StatelessWidget {
  const InfoBanner({super.key, required this.text, this.kind = BannerKind.info, this.icon});

  final String text;
  final BannerKind kind;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final palette = Palette.of(context);
    final color = switch (kind) {
      BannerKind.info => Theme.of(context).colorScheme.primary,
      BannerKind.warning => palette.warning,
      BannerKind.danger => palette.danger,
      BannerKind.success => palette.success,
    };
    final symbol = icon ??
        switch (kind) {
          BannerKind.info => Icons.info_outline_rounded,
          BannerKind.warning => Icons.warning_amber_rounded,
          BannerKind.danger => Icons.error_outline_rounded,
          BannerKind.success => Icons.check_circle_outline_rounded,
        };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.09),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.35)),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(symbol, color: color, size: 20),
        const SizedBox(width: 10),
        Expanded(child: Text(text, style: Theme.of(context).textTheme.bodyMedium)),
      ]),
    );
  }
}

/// A search field for the long lists.
class SearchField extends StatelessWidget {
  const SearchField({super.key, required this.controller, required this.hint, this.autofocus = false, this.onSubmitted});

  final TextEditingController controller;
  final String hint;
  final bool autofocus;
  final ValueChanged<String>? onSubmitted;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return ValueListenableBuilder<TextEditingValue>(
      valueListenable: controller,
      builder: (context, value, _) => TextField(
        controller: controller,
        autofocus: autofocus,
        onSubmitted: onSubmitted,
        decoration: InputDecoration(
          hintText: hint,
          prefixIcon: const Icon(Icons.search_rounded),
          suffixIcon: value.text.isEmpty
              ? null
              : IconButton(
                  tooltip: l.searchClear,
                  icon: const Icon(Icons.close_rounded),
                  onPressed: controller.clear,
                ),
        ),
      ),
    );
  }
}

/// Small grey heading above a group.
class SectionLabel extends StatelessWidget {
  const SectionLabel(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 6, bottom: 10),
        child: Semantics(
          header: true,
          child: Text(
            text,
            style: Theme.of(context).textTheme.labelLarge?.copyWith(
                  color: Palette.of(context).muted,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.3,
                ),
          ),
        ),
      );
}

/// Folds case and accents for searching: "muller" finds "Müller".
String searchKey(String text) {
  const from = 'àáâãäåāăąçćčďđèéêëēėęěğìíîïīįıłľñńňòóôõöøōőŕřśšşșťţțùúûüūůűųýÿźżž';
  const to = 'aaaaaaaaacccddeeeeeeeegiiiiiiillnnnoooooooorrsssstttuuuuuuuuyyzzz';
  final lower = text.toLowerCase();
  final out = StringBuffer();
  for (final rune in lower.runes) {
    final c = String.fromCharCode(rune);
    final i = from.indexOf(c);
    out.write(i >= 0 ? to[i] : (c == 'ß' ? 'ss' : c));
  }
  return out.toString();
}

bool matches(String query, Iterable<String> fields) {
  final q = searchKey(query.trim());
  if (q.isEmpty) return true;
  final words = q.split(RegExp(r'\s+'));
  final haystack = fields.map(searchKey).join(' ');
  return words.every(haystack.contains);
}
