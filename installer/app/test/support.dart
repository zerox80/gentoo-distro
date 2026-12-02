import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:oboro_installer/backend/fake_backend.dart';
import 'package:oboro_installer/state/installer_state.dart';

/// The fixtures: catalogs and a disk scan made from the live system's data
/// (see installer/tests and scripts/image-data.sh).
final fixtures = Directory('test/fixtures');

FakeBackend fakeBackend(
        {bool alreadyRunning = false,
        String? failAt,
        String scanFile = 'scan_laptop.json',
        bool instant = true,
        bool secureBoot = true,
        bool tpm2 = false,
        bool passphraseGenerator = true}) =>
    FakeBackend(
        fixtures: fixtures,
        alreadyRunning: alreadyRunning,
        failAt: failAt,
        scanFile: scanFile,
        instant: instant,
        secureBoot: secureBoot,
        tpm2: tpm2,
        passphraseGenerator: passphraseGenerator);

/// A clock the tests move by hand, so that the double-click guard can be
/// tested without waiting.
class FakeClock {
  DateTime now = DateTime.utc(2026, 11, 29, 12);

  DateTime call() => now;

  void pass([Duration d = const Duration(seconds: 1)]) => now = now.add(d);
}

Future<(InstallerState, FakeBackend, FakeClock)> started({
  String locale = 'en_US.UTF-8',
  bool alreadyRunning = false,
  String? failAt,
  String scanFile = 'scan_laptop.json',
  bool secureBoot = true,
  bool tpm2 = false,
  bool passphraseGenerator = true,
}) async {
  final backend = fakeBackend(
      alreadyRunning: alreadyRunning,
      failAt: failAt,
      scanFile: scanFile,
      secureBoot: secureBoot,
      tpm2: tpm2,
      passphraseGenerator: passphraseGenerator);
  final clock = FakeClock();
  final state = InstallerState(backend, initialLocale: locale, clock: clock.call);
  await state.start();
  clock.pass();
  return (state, backend, clock);
}

/// Walks the state to the summary page with a complete account.
Future<void> toSummary(InstallerState state, FakeClock clock, {String disk = '/dev/sdb', String? choice}) async {
  while (state.step != WizardStep.disk) {
    clock.pass();
    state.next();
  }
  state.selectDisk(disk);
  if (choice != null) state.selectChoice(choice);
  // Encryption (left off) and the optional software, as far as the account.
  while (state.step != WizardStep.account) {
    clock.pass();
    if (!state.next()) break;
  }
  state.updateAccount((a) {
    a.setFullname('Jana Müller');
    a.password = 'geheim-123';
    a.repeat = 'geheim-123';
  });
  clock.pass();
  state.next();
  await settle();
}

/// Lets the answers of the fake helper arrive.
Future<void> settle() => pumpEventQueue();
