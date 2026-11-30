import 'package:material_ui/material_ui.dart';

import '../../backend/model.dart';
import '../../l10n/generated/app_localizations.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/pick_list.dart';

class KeyboardPage extends StatefulWidget {
  const KeyboardPage({super.key});

  @override
  State<KeyboardPage> createState() => _KeyboardPageState();
}

class _KeyboardPageState extends State<KeyboardPage> {
  final _search = TextEditingController();
  final _test = TextEditingController();

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _search.dispose();
    _test.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final catalog = state.catalog!;
    final query = _search.text;
    final layouts = catalog.keyboards
        .where((k) => matches(query, [k.name, k.english, k.layout, for (final v in k.variants) v.name]))
        .toList();
    final current = catalog.keyboard(state.layout);

    final list = PickList<KeyboardLayout>(
      key: ValueKey('layouts-${layouts.length}'),
      items: layouts,
      selected: (k) => k.layout == state.layout,
      title: (k) => k.name,
      subtitle: (k) => k.name == k.english ? null : k.english,
      onSelect: (k) => state.selectKeyboard(k.layout),
      emptyText: l.noMatch(query),
      semanticLabel: l.stepKeyboard,
    );

    final variants = current == null
        ? const SizedBox()
        : Container(
            decoration: BoxDecoration(
              color: Palette.of(context).card,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: Palette.of(context).outline),
            ),
            clipBehavior: Clip.antiAlias,
            child: ListView(children: [
              _VariantRow(
                title: '${current.name} · ${l.keyboardStandard}',
                selected: state.variant.isEmpty,
                onTap: () => state.selectKeyboard(current.layout),
              ),
              for (final v in current.variants)
                _VariantRow(
                  title: v.name,
                  selected: state.variant == v.variant,
                  onTap: () => state.selectKeyboard(current.layout, v.variant),
                ),
            ]),
          );

    final test = TextField(
      controller: _test,
      decoration: InputDecoration(
        labelText: l.keyboardTestLabel,
        hintText: l.keyboardTestHint,
        prefixIcon: const Icon(Icons.keyboard_alt_outlined),
      ),
    );

    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      PageHeader(title: l.keyboardTitle, subtitle: l.keyboardSubtitle),
      Expanded(
        child: LayoutBuilder(builder: (context, constraints) {
          final wide = constraints.maxWidth > 760;
          final left = Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            SearchField(controller: _search, hint: l.keyboardSearchHint, autofocus: true),
            const SizedBox(height: 12),
            Expanded(child: list),
          ]);
          final right = Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            SectionLabel(l.keyboardVariants),
            Expanded(child: variants),
            const SizedBox(height: 14),
            test,
            if (state.needsLatinCompanion) ...[
              const SizedBox(height: 12),
              InfoBanner(text: l.keyboardLatinCompanion(state.keyboardName), icon: Icons.language_rounded),
            ],
            if (state.inputMethod case final engine?) ...[
              const SizedBox(height: 12),
              InfoBanner(
                text: l.keyboardInputMethod(
                    l.inSentence(catalog.language(state.locale)?.languageName ?? state.locale), l.engineName(engine)),
                icon: Icons.translate_rounded,
              ),
            ],
          ]);
          if (wide) {
            return Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Expanded(flex: 5, child: left),
              const SizedBox(width: 20),
              Expanded(flex: 4, child: right),
            ]);
          }
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Expanded(flex: 3, child: left),
            const SizedBox(height: 14),
            Expanded(flex: 3, child: right),
          ]);
        }),
      ),
    ]);
  }
}

class _VariantRow extends StatelessWidget {
  const _VariantRow({required this.title, required this.selected, required this.onTap});

  final String title;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Semantics(
      selected: selected,
      inMutuallyExclusiveGroup: true,
      button: true,
      child: Material(
        color: selected ? theme.colorScheme.primary.withValues(alpha: 0.10) : Colors.transparent,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(children: [
              Expanded(
                child: Text(title,
                    style: theme.textTheme.bodyMedium?.copyWith(fontWeight: selected ? FontWeight.w700 : FontWeight.w500)),
              ),
              if (selected) Icon(Icons.check_rounded, color: theme.colorScheme.primary, size: 20),
            ]),
          ),
        ),
      ),
    );
  }
}
