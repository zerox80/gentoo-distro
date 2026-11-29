import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../backend/model.dart';
import '../../l10n/generated/app_localizations.dart';
import '../scope.dart';
import '../texts.dart';
import '../widgets/common.dart';
import '../widgets/pick_list.dart';

class TimezonePage extends StatefulWidget {
  const TimezonePage({super.key, this.now});

  /// For the tests: the clock the zone times are shown for.
  final DateTime Function()? now;

  @override
  State<TimezonePage> createState() => _TimezonePageState();
}

class _TimezonePageState extends State<TimezonePage> {
  final _search = TextEditingController();
  Timer? _tick;

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
    // The times shown move on with the clock.
    _tick = Timer.periodic(const Duration(seconds: 20), (_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _tick?.cancel();
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final catalog = state.catalog!;
    final query = _search.text;
    final zones = catalog.timezones
        .where((z) => matches(query, [z.city, z.countryName, z.zone, z.comment, if (z.zone == 'UTC') l.timezoneUtc]))
        .toList();
    final now = (widget.now ?? DateTime.now)().toUtc();
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      PageHeader(title: l.timezoneTitle, subtitle: l.timezoneSubtitle),
      SearchField(controller: _search, hint: l.timezoneSearchHint, autofocus: true),
      const SizedBox(height: 12),
      Expanded(
        child: PickList<Zone>(
          key: ValueKey('zones-${zones.length}'),
          items: zones,
          selected: (z) => z.zone == state.timezone,
          title: (z) => z.zone == 'UTC' ? l.timezoneUtc : '${z.city} · ${z.countryName}',
          // zone.tab's notes are English only, so the zone's own name is shown.
          subtitle: (z) => ltr(z.zone),
          trailing: (z) => zoneTime(z, l.localeName, now),
          onSelect: (z) => state.selectTimezone(z.zone),
          emptyText: l.noMatch(query),
          semanticLabel: l.stepTimezone,
        ),
      ),
    ]);
  }
}
