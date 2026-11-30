import 'package:material_ui/material_ui.dart';

import '../../backend/model.dart';
import '../../l10n/generated/app_localizations.dart';
import '../../state/installer_state.dart';
import '../scope.dart';
import '../widgets/common.dart';
import '../widgets/moon.dart';
import '../widgets/pick_list.dart';

/// The locales offered first: one per language the window is translated
/// into, in that language's main country.
const suggestedLocales = [
  'en_US.UTF-8', 'en_GB.UTF-8', 'de_DE.UTF-8', 'fr_FR.UTF-8', 'es_ES.UTF-8', 'it_IT.UTF-8',
  'pt_BR.UTF-8', 'pt_PT.UTF-8', 'nl_NL.UTF-8', 'pl_PL.UTF-8', 'tr_TR.UTF-8', 'ru_RU.UTF-8',
  'uk_UA.UTF-8', 'ja_JP.UTF-8', 'zh_CN.UTF-8', 'zh_TW.UTF-8', 'ko_KR.UTF-8', 'ar_EG.UTF-8',
];

class LanguagePage extends StatefulWidget {
  const LanguagePage({super.key});

  @override
  State<LanguagePage> createState() => _LanguagePageState();
}

class _LanguagePageState extends State<LanguagePage> {
  final _search = TextEditingController();

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final catalog = state.catalog!;
    final query = _search.text;
    final List<LanguageEntry> shown;
    if (query.trim().isEmpty) {
      final suggested = [
        for (final name in suggestedLocales) ?catalog.language(name),
      ];
      final rest = catalog.languages.where((e) => !suggestedLocales.contains(e.locale));
      shown = [...suggested, ...rest];
    } else {
      shown = catalog.languages
          .where((e) => matches(query, [e.nativeLanguage, e.nativeCountry, e.languageName, e.countryName, e.locale]))
          .toList();
    }
    final current = catalog.language(state.locale);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Row(children: [
        const HazyMoon(size: 64),
        const SizedBox(width: 18),
        Expanded(
          child: PageHeader(title: l.welcomeTitle(state.distroName), subtitle: l.welcomeSubtitle),
        ),
      ]),
      SearchField(controller: _search, hint: l.languageSearchHint, autofocus: true),
      const SizedBox(height: 12),
      if (current != null && !isTranslated(state.locale)) ...[
        InfoBanner(text: l.languageNotTranslated(current.nativeLanguage), icon: Icons.translate_rounded),
        const SizedBox(height: 12),
      ],
      Expanded(
        child: PickList<LanguageEntry>(
          key: ValueKey('languages-${query.isEmpty}'),
          items: shown,
          selected: (e) => e.locale == state.locale,
          title: (e) => e.nativeTitle,
          subtitle: (e) => e.shownTitle == e.nativeTitle ? null : e.shownTitle,
          onSelect: (e) => state.selectLocale(e.locale),
          emptyText: l.noMatch(query),
          semanticLabel: l.stepLanguage,
        ),
      ),
    ]);
  }
}
