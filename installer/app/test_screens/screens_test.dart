// Pictures of every page, in several languages and both colour schemes, for
// looking at the window without starting it:
//
//     scripts/flutter.sh test --update-goldens test_screens
//
// They land in test_screens/goldens. Needs the fonts the live system uses
// (Adwaita Sans, Noto Sans CJK, Noto Sans Arabic) under /fonts, which
// scripts/flutter.sh mounts from the host when it has them.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:oboro_installer/app.dart';
import 'package:oboro_installer/backend/fake_backend.dart';
import 'package:oboro_installer/backend/model.dart';
import 'package:oboro_installer/platform/window.dart';
import 'package:oboro_installer/state/installer_state.dart';

import '../test/support.dart';

Future<void> _font(String family, List<String> paths) async {
  final loader = FontLoader(family);
  var any = false;
  for (final path in paths) {
    final file = File(path);
    if (!file.existsSync()) continue;
    loader.addFont(Future.value(ByteData.sublistView(file.readAsBytesSync())));
    any = true;
  }
  if (any) await loader.load();
}

Future<void> loadFonts() async {
  await _font('Adwaita Sans', [
    '/fonts/adwaita-sans-fonts/AdwaitaSans-Regular.ttf',
    '/fonts/adwaita-sans-fonts/AdwaitaSans-Italic.ttf',
  ]);
  await _font('Adwaita Mono', ['/fonts/adwaita-mono-fonts/AdwaitaMono-Regular.ttf']);
  await _font('Noto Sans CJK SC', ['/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc']);
  await _font('Noto Sans Arabic', ['/fonts/google-noto-vf/NotoSansArabic[wght].ttf']);
  await _font('MaterialIcons', ['/opt/flutter/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf']);
}

class _Shot {
  _Shot(this.name, this.locale, this.prepare,
      {this.dark = false, this.size = const ui.Size(1280, 800), this.tpm2 = false});

  final String name;
  final String locale;
  final Future<void> Function(InstallerState state, FakeBackend backend, FakeClock clock) prepare;
  final bool dark;
  final ui.Size size;
  // A computer with a TPM 2.0, where the encryption page offers it.
  final bool tpm2;
}

Future<void> toStep(InstallerState state, FakeClock clock, WizardStep step) async {
  while (state.step != step) {
    if (state.step == WizardStep.disk && state.selectedChoice == null) {
      state.selectDisk('/dev/nvme0n1');
      state.selectChoice('whole-disk');
    }
    if (state.step == WizardStep.account) {
      state.updateAccount((a) {
        a.setFullname('Jana Müller');
        a.password = 'Mond-Licht-42';
        a.repeat = 'Mond-Licht-42';
      });
    }
    clock.pass();
    if (!state.next()) break;
  }
  await pumpEventQueue();
}

void main() {
  setUpAll(loadFonts);

  final shots = <_Shot>[];
  for (final locale in ['en_US.UTF-8', 'de_DE.UTF-8', 'ja_JP.UTF-8', 'ar_EG.UTF-8']) {
    final tag = locale.substring(0, 2);
    shots.addAll([
      _Shot('$tag-1-language', locale, (s, b, c) async {}),
      _Shot('$tag-2-keyboard', locale, (s, b, c) => toStep(s, c, WizardStep.keyboard)),
      _Shot('$tag-3-timezone', locale, (s, b, c) => toStep(s, c, WizardStep.timezone)),
      _Shot('$tag-4-disk', locale, (s, b, c) async {
        await toStep(s, c, WizardStep.disk);
        s.selectDisk('/dev/nvme0n1');
        s.selectChoice('free-space');
      }),
      _Shot('$tag-4b-encryption', locale, (s, b, c) async {
        await toStep(s, c, WizardStep.encryption);
        s.setEncryptionMode('tpm');
        s.updatePassphrase(value: 'Mond-Licht-42', repeat: 'Mond-Licht-42');
      }, tpm2: true),
      _Shot('$tag-4c-encryption-made', locale, (s, b, c) async {
        await toStep(s, c, WizardStep.encryption);
        s.setEncryptionMode('password');
        await s.generatePassphrase();
      }),
      _Shot('$tag-5-software', locale, (s, b, c) => toStep(s, c, WizardStep.software)),
      _Shot('$tag-6-account', locale, (s, b, c) => toStep(s, c, WizardStep.account)),
      _Shot('$tag-7-summary', locale, (s, b, c) async {
        await toStep(s, c, WizardStep.summary);
        s.setTicked('erase', true);
        await pumpEventQueue();
      }),
      _Shot('$tag-8-progress', locale, (s, b, c) async {
        await toStep(s, c, WizardStep.summary);
        s.phase = Phase.installing;
        s.installStarted = c.now.subtract(const Duration(minutes: 3));
        s.progress = ProgressEvent.fromJson({
          'step': 'copy', 'fraction': 0.42, 'step_fraction': 0.5,
          'steps': ['prepare', 'copy', 'mount', 'configure', 'extras', 'bootloader', 'verify', 'finish'],
        });
      }),
      _Shot('$tag-9-done', locale, (s, b, c) async {
        await toStep(s, c, WizardStep.summary);
        s.phase = Phase.finished;
      }),
    ]);
  }
  // The window fills the screen: a large one, and the smallest it meets.
  shots.addAll([
    _Shot('full-hd-de-4-disk', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.disk);
      s.selectDisk('/dev/nvme0n1');
      s.selectChoice('free-space');
    }, size: const ui.Size(1920, 1080)),
    _Shot('full-hd-de-4b-encryption', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.encryption);
      s.setEncryptionMode('tpm');
      s.updatePassphrase(value: 'Mond-Licht-42', repeat: 'Mond-Licht-42');
    }, size: const ui.Size(1920, 1080), tpm2: true),
    _Shot('full-hd-de-7-summary', 'de_DE.UTF-8', (s, b, c) => toStep(s, c, WizardStep.summary),
        size: const ui.Size(1920, 1080)),
    _Shot('small-de-6-account', 'de_DE.UTF-8', (s, b, c) => toStep(s, c, WizardStep.account),
        size: const ui.Size(1024, 768)),
    _Shot('small-de-4b-encryption', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.encryption);
      s.setEncryptionMode('tpm');
    }, size: const ui.Size(1024, 768), tpm2: true),
    _Shot('small-de-4-disk', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.disk);
      s.selectDisk('/dev/nvme0n1');
      s.selectChoice('whole-disk');
    }, size: const ui.Size(1024, 768)),
  ]);
  shots.addAll([
    _Shot('dark-de-1-language', 'de_DE.UTF-8', (s, b, c) async {}, dark: true),
    _Shot('dark-de-4-disk', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.disk);
      s.selectDisk('/dev/nvme0n1');
      s.selectChoice('whole-disk');
    }, dark: true),
    _Shot('dark-de-7-summary', 'de_DE.UTF-8', (s, b, c) => toStep(s, c, WizardStep.summary), dark: true),
    _Shot('dark-de-8-progress', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.summary);
      s.phase = Phase.installing;
      s.progress = ProgressEvent.fromJson({'step': 'configure', 'fraction': 0.81, 'steps': [
        'prepare', 'copy', 'mount', 'configure', 'bootloader', 'verify', 'finish',
      ]});
    }, dark: true),
    _Shot('dark-de-9-failed', 'de_DE.UTF-8', (s, b, c) async {
      await toStep(s, c, WizardStep.summary);
      s.phase = Phase.failed;
      s.finished = FinishedEvent.fromJson({
        'ok': false, 'step': 'bootloader', 'message': 'grub-install failed (1): /boot/efi is not an EFI partition',
        'log': '/run/oboro-installer/install.log',
      });
    }, dark: true),
  ]);

  for (final shot in shots) {
    testWidgets(shot.name, (tester) async {
      tester.view.physicalSize = shot.size;
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.platformBrightnessTestValue = shot.dark ? Brightness.dark : Brightness.light;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);

      late InstallerState state;
      await tester.runAsync(() async {
        final backend = fakeBackend(tpm2: shot.tpm2);
        final clock = FakeClock();
        state = InstallerState(backend, initialLocale: shot.locale, clock: clock.call);
        await state.start();
        clock.pass();
        await shot.prepare(state, backend, clock);
      });
      await tester.pumpWidget(InstallerApp(state: state, window: WindowControl(), animate: false));
      await tester.pump(const Duration(seconds: 1));
      await tester.pump(const Duration(seconds: 1));
      await expectLater(find.byType(InstallerApp), matchesGoldenFile('goldens/${shot.name}.png'));
      await tester.pumpWidget(const SizedBox());
    });
  }
}
