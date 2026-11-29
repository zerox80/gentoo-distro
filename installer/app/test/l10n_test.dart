import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:oboro_installer/state/installer_state.dart';

/// Every translation of the window has every message of the English one,
/// with the same placeholders, and nothing it does not have.
void main() {
  final dir = Directory('lib/l10n');
  Map<String, Object?> read(File f) => (jsonDecode(f.readAsStringSync()) as Map).cast();
  final english = read(File('${dir.path}/app_en.arb'));
  final keys = english.keys.where((k) => !k.startsWith('@')).toSet();
  final files = dir.listSync().whereType<File>().where((f) => f.path.endsWith('.arb')).toList()
    ..sort((a, b) => a.path.compareTo(b.path));

  Set<String> placeholders(String message) {
    // Placeholders are {name}; a plural's own variable counts too.
    return RegExp(r'\{(\w+)[,}]').allMatches(message).map((m) => m.group(1)!).toSet();
  }

  test('there is a file for every language of the window, and no other', () {
    final locales = files.map((f) => read(f)['@@locale']).toSet();
    final expected = uiLocales.map((l) => l.countryCode == null ? l.languageCode : '${l.languageCode}_${l.countryCode}');
    expect(locales, expected.toSet());
  });

  for (final file in files) {
    final name = file.uri.pathSegments.last;
    group(name, () {
      final arb = read(file);

      test('its locale matches its name', () {
        expect('app_${arb['@@locale']}.arb', name);
      });

      test('has every message and no other', () {
        final own = arb.keys.where((k) => !k.startsWith('@')).toSet();
        expect(keys.difference(own), isEmpty, reason: 'missing');
        expect(own.difference(keys), isEmpty, reason: 'unknown');
      });

      test('keeps the placeholders', () {
        for (final key in keys) {
          final message = arb[key];
          if (message is! String) continue;
          expect(placeholders(message), placeholders(english[key] as String), reason: key);
        }
      });

      test('has no empty or padded message', () {
        for (final key in keys) {
          final message = arb[key];
          expect(message, isA<String>(), reason: key);
          if (key == 'listSeparator') continue;
          expect((message as String).trim(), message, reason: key);
          expect(message, isNotEmpty, reason: key);
        }
      });

      test('words plurals the way the language counts', () {
        final message = arb['minutesLeft'] as String;
        expect(message, contains('plural,'));
        expect(message, contains('other{'));
      });

      if (arb['@@locale'] != 'en') {
        test('is a translation, not a copy of the English', () {
          // Names (Windows, Linux, GB, ...) stay the same in every language.
          var same = 0;
          for (final key in keys) {
            if (arb[key] == english[key]) same++;
          }
          expect(same / keys.length, lessThan(0.12), reason: '$same of ${keys.length} are English');
        });
      }
    });
  }
}
