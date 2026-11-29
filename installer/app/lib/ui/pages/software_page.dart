import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';

class SoftwarePage extends StatelessWidget {
  const SoftwarePage({super.key});

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final scan = state.scan!;
    final driver = l.driverText(scan.driver);
    return ListView(padding: EdgeInsets.zero, children: [
      PageHeader(title: l.softwareTitle, subtitle: l.softwareSubtitle),
      if (driver != null) ...[
        InfoBanner(text: driver, icon: Icons.developer_board_rounded),
        const SizedBox(height: 14),
      ],
      for (final extra in scan.extras) ...[
        ChoiceCard(
          radio: false,
          selected: state.extras.contains(extra.key),
          onTap: () => state.setExtra(extra.key, !state.extras.contains(extra.key)),
          icon: extra.key.startsWith('nvidia') ? Icons.videogame_asset_rounded : Icons.movie_filter_rounded,
          title: l.extraTitle(extra),
          subtitle: l.extraBody(extra),
          trailing: Column(mainAxisSize: MainAxisSize.min, children: [
            Checkbox(
              value: state.extras.contains(extra.key),
              onChanged: (on) => state.setExtra(extra.key, on ?? false),
            ),
            if (extra.preselected)
              Text(l.recommended,
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(color: Palette.of(context).success)),
          ]),
        ),
        const SizedBox(height: 10),
      ],
    ]);
  }
}
