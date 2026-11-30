import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:oboro_installer/ui/theme.dart';

/// Contrast ratio of two colours, as WCAG 2 defines it.
double contrast(Color a, Color b) {
  double lum(Color c) {
    double ch(double v) => v <= 0.03928 ? v / 12.92 : math.pow((v + 0.055) / 1.055, 2.4).toDouble();
    return 0.2126 * ch(c.r) + 0.7152 * ch(c.g) + 0.0722 * ch(c.b);
  }

  final (x, y) = (lum(a), lum(b));
  return (math.max(x, y) + 0.05) / (math.min(x, y) + 0.05);
}

void main() {
  for (final brightness in Brightness.values) {
    test('text is readable in the ${brightness.name} theme (WCAG AA, 4.5:1)', () {
      final theme = buildTheme(brightness);
      final palette = theme.extension<Palette>()!;
      final scheme = theme.colorScheme;
      final pairs = {
        'muted text on a card': (palette.muted, palette.card),
        'muted text on the page': (palette.muted, scheme.surface),
        'muted text in the sidebar': (palette.muted, palette.sidebar),
        'text on a card': (scheme.onSurface, palette.card),
        'text on the page': (scheme.onSurface, scheme.surface),
        'a button label': (scheme.onPrimary, scheme.primary),
      };
      for (final MapEntry(key: what, value: (fg, bg)) in pairs.entries) {
        expect(contrast(fg, bg), greaterThanOrEqualTo(4.5), reason: '$what: ${contrast(fg, bg)}');
      }
    });

    test('warnings and errors stand out from the page in the ${brightness.name} theme (3:1)', () {
      final theme = buildTheme(brightness);
      final palette = theme.extension<Palette>()!;
      for (final (what, color) in [('danger', palette.danger), ('warning', palette.warning), ('success', palette.success)]) {
        expect(contrast(color, palette.card), greaterThanOrEqualTo(3.0), reason: what);
      }
    });
  }

  test('the contrast formula is the one of WCAG', () {
    expect(contrast(const Color(0xFF000000), const Color(0xFFFFFFFF)), closeTo(21, 0.01));
    expect(contrast(const Color(0xFF777777), const Color(0xFFFFFFFF)), closeTo(4.48, 0.02));
    expect(ui.Brightness.dark, Brightness.dark);
  });
}
