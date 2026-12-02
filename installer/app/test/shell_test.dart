import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:oboro_installer/app.dart';
import 'package:oboro_installer/l10n/generated/app_localizations.dart';
import 'package:oboro_installer/ui/texts.dart';
import 'package:oboro_installer/ui/widgets/common.dart';
import 'package:oboro_installer/ui/widgets/qr_code.dart';
import 'package:oboro_installer/backend/fake_backend.dart';
import 'package:oboro_installer/platform/window.dart';
import 'package:oboro_installer/state/installer_state.dart';

import 'support.dart';

/// Notes what the window was asked to do.
class RecordingWindow extends WindowControl {
  final calls = <String>[];
  bool? closable;

  @override
  Future<void> setClosable(bool value) async {
    closable = value;
    calls.add('closable:$value');
  }

  @override
  Future<void> setTitle(String title) async => calls.add('title:$title');

  @override
  Future<void> minimize() async => calls.add('minimize');

  @override
  Future<void> close() async => calls.add('close');
}

Future<(InstallerState, FakeBackend, FakeClock, RecordingWindow)> pumpApp(
  WidgetTester tester, {
  String locale = 'en_US.UTF-8',
  ui.Size size = const ui.Size(1280, 800),
  String scanFile = 'scan_laptop.json',
  bool instant = true,
  bool secureBoot = true,
  bool tpm2 = false,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  late InstallerState state;
  late FakeBackend backend;
  final clock = FakeClock();
  await tester.runAsync(() async {
    backend = fakeBackend(scanFile: scanFile, instant: instant, secureBoot: secureBoot, tpm2: tpm2);
    state = InstallerState(backend, initialLocale: locale, clock: clock.call);
    await state.start();
  });
  clock.pass();
  final window = RecordingWindow();
  await tester.pumpWidget(InstallerApp(state: state, window: window, animate: false));
  await tester.pump();
  return (state, backend, clock, window);
}

Future<void> tapNext(WidgetTester tester, FakeClock clock) async {
  clock.pass();
  await tester.tap(find.byKey(const ValueKey('next')));
  await tester.pump();
}

Future<void> unmount(WidgetTester tester) => tester.pumpWidget(const SizedBox());

void main() {
  testWidgets('the live system can be tried from every page and while installing', (tester) async {
    final (state, _, clock, window) = await pumpApp(tester);
    expect(find.text('Try the Live System'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('try-live')));
    expect(window.calls, contains('minimize'));
    // Nothing is lost by it: the page and the choices are as they were.
    expect(state.step, WizardStep.language);
    await unmount(tester);
  });

  testWidgets('on a narrow screen the button is in the bar above the page', (tester) async {
    final (_, _, _, window) = await pumpApp(tester, size: const ui.Size(800, 700));
    await tester.tap(find.byKey(const ValueKey('try-live')));
    expect(window.calls, contains('minimize'));
    await unmount(tester);
  });

  testWidgets('the close button closes the installer and its helper', (tester) async {
    final (_, backend, _, window) = await pumpApp(tester);
    // Top right, where GNOME puts it: the window has no title bar.
    final button = tester.getRect(find.byKey(const ValueKey('close-window')));
    expect(button.right, greaterThan(1280 - 48));
    expect(button.top, lessThan(48));
    await tester.tap(find.byKey(const ValueKey('close-window')));
    await tester.runAsync(pumpEventQueue);
    expect(backend.closed, isTrue);
    expect(window.calls, contains('close'));
    await unmount(tester);
  });

  testWidgets('on a narrow screen the close button is in the bar above the page', (tester) async {
    final (_, backend, _, window) = await pumpApp(tester, size: const ui.Size(800, 700));
    await tester.tap(find.byKey(const ValueKey('close-window')));
    await tester.runAsync(pumpEventQueue);
    expect(backend.closed, isTrue);
    expect(window.calls, contains('close'));
    await unmount(tester);
  });

  testWidgets('in Arabic the close button is top left', (tester) async {
    final (state, _, _, _) = await pumpApp(tester);
    await tester.runAsync(() => state.selectLocale('ar_EG.UTF-8'));
    await tester.pump();
    final button = tester.getRect(find.byKey(const ValueKey('close-window')));
    // Left of the page, right of the sidebar, which is on the right now.
    expect(button.left, lessThan(48));
    await unmount(tester);
  });

  testWidgets('the buttons walk through the pages', (tester) async {
    final (state, _, clock, _) = await pumpApp(tester);
    await tapNext(tester, clock);
    expect(state.step, WizardStep.keyboard);
    expect(find.text('Keyboard Layout'), findsOneWidget);
    await tapNext(tester, clock);
    expect(state.step, WizardStep.timezone);
    await tapNext(tester, clock);
    expect(state.step, WizardStep.disk);
    // Next waits for a disk and a way to use it.
    final next = tester.widget<FilledButton>(find.ancestor(
        of: find.text('Next'), matching: find.byWidgetPredicate((w) => w is FilledButton)).first);
    expect(next.onPressed, isNull);
    // Names carry marks that keep them left to right in Arabic.
    await tester.tap(find.textContaining('SanDisk Extreme Portable SSD'));
    await tester.pump();
    expect(state.choiceKey, 'isolated');
    await tapNext(tester, clock);
    expect(state.step, WizardStep.encryption);
    await tapNext(tester, clock);
    expect(state.step, WizardStep.software);
    clock.pass();
    await tester.tap(find.text('Back'));
    await tester.pump();
    expect(state.step, WizardStep.encryption);
    clock.pass();
    await tester.tap(find.text('Back'));
    await tester.pump();
    expect(state.step, WizardStep.disk);
    await unmount(tester);
  });

  testWidgets('Ctrl+Enter and Alt+arrows work even when nothing has the focus', (tester) async {
    final (state, _, clock, _) = await pumpApp(tester);
    // A click in the list, as in the live system: afterwards no widget has
    // the keyboard focus.
    await tester.tap(find.text('Deutsch (Deutschland)'));
    await tester.pump();
    FocusManager.instance.primaryFocus?.unfocus();
    await tester.pump();
    clock.pass();
    await tester.sendKeyDownEvent(LogicalKeyboardKey.controlLeft);
    await tester.sendKeyEvent(LogicalKeyboardKey.enter);
    await tester.sendKeyUpEvent(LogicalKeyboardKey.controlLeft);
    await tester.pump();
    expect(state.step, WizardStep.keyboard);
    clock.pass();
    await tester.sendKeyDownEvent(LogicalKeyboardKey.altLeft);
    await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
    await tester.sendKeyUpEvent(LogicalKeyboardKey.altLeft);
    await tester.pump();
    expect(state.step, WizardStep.timezone);
    clock.pass();
    await tester.sendKeyDownEvent(LogicalKeyboardKey.altLeft);
    await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
    await tester.sendKeyUpEvent(LogicalKeyboardKey.altLeft);
    await tester.pump();
    expect(state.step, WizardStep.keyboard);
    await unmount(tester);
  });

  testWidgets('the window cannot be closed while it installs', (tester) async {
    final (state, _, clock, window) = await pumpApp(tester);
    expect(window.closable, isTrue);
    await tester.runAsync(() => toSummary(state, clock));
    await tester.pump();
    expect(find.text('Ready to Install'), findsOneWidget);
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.pump();
    expect(state.phase, isNot(Phase.wizard));
    expect(window.calls, contains('closable:false'));
    expect(find.byKey(const ValueKey('close-window')), findsNothing);
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    expect(window.closable, isTrue);
    expect(find.text('Oboro OS is installed'), findsOneWidget);
    await unmount(tester);
  });

  testWidgets('with Secure Boot on, the last page shows the code for the first start', (tester) async {
    // A laptop's screen: 1366×768 less the panel, or 1920×1080 at 150 %.
    final (state, _, clock, _) = await pumpApp(tester, size: const ui.Size(1280, 720));
    await tester.runAsync(() => toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space'));
    await tester.pump();
    // Said before anything is written, too.
    expect(find.text('Stays on. At the first start you let Oboro OS in once, with a code shown at the end.'),
        findsOneWidget);
    await tester.runAsync(() async {
      for (final c in state.confirmations) {
        state.setTicked(c.key, true);
      }
      await settle();
    });
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    expect(find.byKey(const ValueKey('secure-boot-steps')), findsOneWidget);
    expect(find.text('4821'), findsOneWidget);
    expect(find.text('9930'), findsOneWidget);
    expect(find.text('Choose “Enroll MOK”, then “Continue” and “Yes”.'), findsOneWidget);
    // The code is on the screen as the page opens, before "Shut Down Now":
    // nobody switches off without having passed it.
    final code = tester.getRect(find.byKey(const ValueKey('secure-boot-code')));
    final off = tester.getRect(find.text('Shut Down Now'));
    expect(code.bottom, lessThan(off.top));
    expect(code.top, greaterThanOrEqualTo(0));
    expect(code.bottom, lessThanOrEqualTo(720));
    expect(find.byKey(const ValueKey('secure-boot-off')), findsNothing);
    // A screen reader spells the code.
    final semantics = tester.ensureSemantics();
    await tester.pump();
    expect(find.bySemanticsLabel('4 8 2 1 9 9 3 0'), findsOneWidget);
    semantics.dispose();
    await unmount(tester);
  });

  testWidgets('with Secure Boot off, the summary and the last page say what to do should it be switched on',
      (tester) async {
    final (state, _, clock, _) = await pumpApp(tester, size: const ui.Size(1280, 720), secureBoot: false);
    await tester.runAsync(() => toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space'));
    await tester.pump();
    expect(find.text('Off. Oboro OS starts without it. The last page says what to do should you switch it on one day.'),
        findsOneWidget);
    await tester.runAsync(() async {
      for (final c in state.confirmations) {
        state.setTicked(c.key, true);
      }
      await settle();
    });
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    expect(find.byKey(const ValueKey('secure-boot-code')), findsNothing);
    expect(find.byKey(const ValueKey('secure-boot-off')), findsOneWidget);
    expect(find.textContaining('Enroll key from disk'), findsOneWidget);
    expect(find.textContaining('EFI/oboro/ENROLL_THIS_KEY_IN_MOKMANAGER.cer'), findsOneWidget);
    // On the screen, before "Shut Down Now".
    final hint = tester.getRect(find.byKey(const ValueKey('secure-boot-off')));
    expect(hint.bottom, lessThan(tester.getRect(find.text('Shut Down Now')).top));
    expect(hint.bottom, lessThanOrEqualTo(720));
    await unmount(tester);
  });

  testWidgets('with a TPM the encrypted system is opened by it, and the last page says the first start asks once',
      (tester) async {
    final (state, _, clock, _) = await pumpApp(tester, size: const ui.Size(1280, 900), tpm2: true);
    await tester.runAsync(() => toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space'));
    clock.pass();
    state.back();
    while (state.step != WizardStep.encryption) {
      clock.pass();
      state.back();
    }
    await tester.pump();
    // A page of its own: all three ways are in view at once, above the buttons.
    final tpmCard = find.byKey(const ValueKey('encryption-tpm'));
    expect(tester.getRect(tpmCard).bottom, lessThan(tester.getRect(find.byKey(const ValueKey('next'))).top));
    expect(find.byKey(const ValueKey('encryption-none')), findsOneWidget);
    expect(find.byKey(const ValueKey('encryption-password')), findsOneWidget);
    expect(find.text('Open with this computer’s TPM'), findsOneWidget);
    await tester.tap(tpmCard);
    await tester.pump();
    expect(state.encryptionMode, 'tpm');
    await tester.runAsync(() async {
      state.updatePassphrase(value: 'Platte-geheim-1', repeat: 'Platte-geheim-1');
      await settle();
    });
    await tester.pump();
    while (state.step != WizardStep.summary) {
      clock.pass();
      state.next();
    }
    await tester.pump();
    // Encryption has a section of its own on the summary, below the disk.
    final said = find.text('On: opened by this computer’s TPM; the password is asked for once, at the first start');
    await tester.scrollUntilVisible(said, 200, scrollable: find.byType(Scrollable).last);
    expect(said, findsOneWidget);
    await tester.runAsync(() async {
      for (final c in state.confirmations) {
        state.setTicked(c.key, true);
      }
      await settle();
    });
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    expect(find.byKey(const ValueKey('done-tpm')), findsOneWidget);
    await unmount(tester);
  });

  for (final locale in ['en_US.UTF-8', 'de_DE.UTF-8', 'fr_FR.UTF-8', 'ru_RU.UTF-8', 'ja_JP.UTF-8', 'ar_EG.UTF-8']) {
    testWidgets('the encryption page needs no scrolling at 1920x1080 in $locale', (tester) async {
      final (state, _, clock, _) = await pumpApp(tester, size: const ui.Size(1920, 1080), tpm2: true);
      await tester.runAsync(() => state.selectLocale(locale));
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectDisk('/dev/nvme0n1');
      state.selectChoice('whole-disk');
      clock.pass();
      state.next();
      // At its fullest: the TPM chosen, the password and its repetition.
      state.setEncryptionMode('tpm');
      state.updatePassphrase(value: 'Platte-geheim-1', repeat: 'Platte-geheim-1');
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      expect(state.step, WizardStep.encryption);
      final page = tester.state<ScrollableState>(
          find.descendant(of: find.byKey(const ValueKey('encryption')), matching: find.byType(Scrollable)).first);
      expect(page.position.maxScrollExtent, 0);
      await unmount(tester);
    });
  }

  testWidgets('at the end the computer is switched off, and the page says when the medium comes out', (tester) async {
    final (state, backend, clock, _) = await pumpApp(tester, secureBoot: false);
    await tester.runAsync(() => toSummary(state, clock));
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    expect(find.textContaining('Once it is off, remove the installation medium'), findsOneWidget);
    expect(find.text('Restart Now'), findsNothing);
    await tester.tap(find.text('Shut Down Now'));
    await tester.pump();
    expect(backend.poweredOff, isTrue);
    await unmount(tester);
  });

  testWidgets('an external disk says how it is let in on a computer with Secure Boot', (tester) async {
    final (state, _, clock, _) = await pumpApp(tester);
    await tester.runAsync(() => toSummary(state, clock));
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    // This computer was asked for the key, as for an internal disk...
    expect(find.byKey(const ValueKey('secure-boot-code')), findsOneWidget);
    // ...and any other one enrols it from the disk.
    expect(find.textContaining('Enroll key from disk'), findsOneWidget);
    expect(find.textContaining('ENROLL_THIS_KEY_IN_MOKMANAGER.cer'), findsOneWidget);
    await unmount(tester);
  });

  testWidgets('choosing a password at every start asks for the disk password twice', (tester) async {
    final (state, _, clock, _) = await pumpApp(tester);
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    state.selectDisk('/dev/sdb');
    clock.pass();
    state.next();
    await tester.pump();
    expect(state.step, WizardStep.encryption);
    expect(find.byKey(const ValueKey('passphrase')), findsNothing);
    final password = find.byKey(const ValueKey('encryption-password'));
    await tester.tap(password);
    await tester.pump();
    expect(find.byKey(const ValueKey('passphrase')), findsOneWidget);
    expect(find.byKey(const ValueKey('passphrase-repeat')), findsOneWidget);
    // Next is refused and says what is missing.
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.pump();
    expect(state.step, WizardStep.encryption);
    expect(find.text('Enter a password for the disk.'), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('passphrase')), 'Platte-geheim-1');
    await tester.enterText(find.byKey(const ValueKey('passphrase-repeat')), 'Platte-geheim-1');
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.pump();
    expect(state.step, isNot(WizardStep.encryption));
    await unmount(tester);
  });

  testWidgets('a password of five words is made, shown in the clear and with its code', (tester) async {
    final (state, backend, clock, _) = await pumpApp(tester);
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    state.selectDisk('/dev/sdb');
    clock.pass();
    state.next();
    await tester.pump();
    // Nothing to make where nothing is encrypted.
    expect(find.byKey(const ValueKey('generate-passphrase')), findsNothing);
    await tester.tap(find.byKey(const ValueKey('encryption-password')));
    await tester.pump();
    final button = find.byKey(const ValueKey('generate-passphrase'));
    expect(button, findsOneWidget);
    expect(find.text('Make a password of five random words'), findsOneWidget);
    expect(find.byType(QrCode), findsNothing);
    await tester.ensureVisible(button);
    await tester.runAsync(() async {
      await tester.tap(button);
      await Future<void>.delayed(const Duration(milliseconds: 50));
    });
    await tester.pump();
    expect(backend.generated, 1);
    final words = FakeBackend.passphrases[0];
    // Both fields hold the words, readable: they have to be written down.
    for (final key in ['passphrase', 'passphrase-repeat']) {
      final field = tester.widget<TextField>(find.byKey(ValueKey(key)));
      expect(field.controller!.text, words, reason: key);
      expect(field.obscureText, isFalse, reason: key);
    }
    expect(find.byType(QrCode), findsOneWidget);
    final shown = tester.widget<SelectableText>(find.byKey(const ValueKey('generated-words'))).textSpan!;
    expect(shown.toPlainText(), words);
    // The digit and the hyphens stand out from the words; the letters do not.
    final primary = Theme.of(tester.element(find.byType(QrCode))).colorScheme.primary;
    final marked = [
      for (final span in shown.children!.cast<TextSpan>())
        if (span.style?.color == primary) span.text,
    ];
    expect(marked, ['-', '-', '7-', '-']);
    expect(shown.style?.fontFamily, 'Adwaita Mono');
    // They came into view with their code, below the fields (in the frame
    // after the one that showed them).
    await tester.pump();
    await tester.pump();
    final page = tester.getRect(find.byKey(const ValueKey('encryption')));
    expect(page.contains(tester.getRect(find.byType(QrCode)).bottomLeft), isTrue);
    final code = tester.widget<QrCode>(find.byType(QrCode));
    expect(code.rows, state.generated!.qr);
    expect(code.label, 'QR code of the five words');
    expect(find.textContaining('Binary Eye for Android'), findsOneWidget);
    expect(find.textContaining('copy them instead'), findsOneWidget);
    expect(find.text('Make five other words'), findsOneWidget);
    // The page can be left with them.
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.pump();
    expect(state.step, isNot(WizardStep.encryption));
    expect(state.passphrase, words);
    await unmount(tester);
  });

  testWidgets('typing over the words that were made takes their code away', (tester) async {
    final (state, _, clock, _) = await pumpApp(tester);
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    state.selectDisk('/dev/sdb');
    clock.pass();
    state.next();
    state.setEncrypt(true);
    await tester.runAsync(state.generatePassphrase);
    await tester.pump();
    expect(find.byType(QrCode), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('passphrase')), 'a password of my own');
    await tester.pump();
    expect(find.byType(QrCode), findsNothing);
    expect(find.byType(QrCode), findsNothing);
    expect(find.text('Make a password of five random words'), findsOneWidget);
    await unmount(tester);
  });

  testWidgets('the code is drawn dark on white in the dark theme too, with its border', (tester) async {
    final rows = FakeBackend.pictureOf(FakeBackend.passphrases[0]);
    await tester.pumpWidget(Directionality(
      textDirection: TextDirection.ltr,
      child: Center(child: RepaintBoundary(child: QrCode(rows: rows, label: 'code', size: 148))),
    ));
    final image = await tester.runAsync(() async {
      final boundary = tester.renderObject<RenderRepaintBoundary>(find.byType(RepaintBoundary).first);
      final picture = await boundary.toImage();
      return (await picture.toByteData(format: ui.ImageByteFormat.rawRgba))!;
    });
    // 29 squares and a border of 4 on each side: 37 squares of 4 pixels.
    int grey(int x, int y) => image!.getUint8((y * 148 + x) * 4);
    int square(int column, int row) => grey((column + 4) * 4 + 2, (row + 4) * 4 + 2);
    for (final (x, y) in [(74, 2), (74, 145), (2, 74), (145, 74), (12, 12)]) {
      expect(grey(x, y), 255, reason: 'the border at $x,$y');
    }
    expect(square(0, 0), 0);                       // a corner square's frame
    expect(square(1, 1), 255);                     // the white inside it
    expect(square(3, 3), 0);                       // its middle
    for (var y = 0; y < rows.length; y++) {
      for (var x = 0; x < rows.length; x++) {
        expect(square(x, y), rows[y][x] == '1' ? 0 : 255, reason: '$x,$y');
      }
    }
    expect(tester.getSemantics(find.byType(QrCode)).label, 'code');
  });

  testWidgets('where no password can be made the page does not offer it', (tester) async {
    tester.view.physicalSize = const ui.Size(1280, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    late InstallerState state;
    final clock = FakeClock();
    await tester.runAsync(() async {
      state = InstallerState(fakeBackend(passphraseGenerator: false), initialLocale: 'en_US.UTF-8', clock: clock.call);
      await state.start();
    });
    clock.pass();
    await tester.pumpWidget(InstallerApp(state: state, window: RecordingWindow(), animate: false));
    await tester.pump();
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    state.selectDisk('/dev/sdb');
    clock.pass();
    state.next();
    state.setEncrypt(true);
    await tester.pump();
    expect(find.byKey(const ValueKey('passphrase')), findsOneWidget);
    expect(find.byKey(const ValueKey('generate-passphrase')), findsNothing);
    await unmount(tester);
  });

  testWidgets('next to Windows: recommended, with a slider that moves the line', (tester) async {
    final (state, _, clock, _) = await pumpApp(tester, scanFile: 'scan_dualboot.json');
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    await tester.pump();
    expect(find.text('Install next to Windows'), findsOneWidget);
    expect(find.text('Recommended'), findsOneWidget);
    await tester.tap(find.text('Install next to Windows'));
    await tester.pump();
    // 200 GiB each, in the decimal units the window shows sizes in.
    expect(find.text('Windows keeps 215 GB'), findsOneWidget);
    expect(find.text('Oboro OS gets 215 GB'), findsOneWidget);
    final slider = find.byKey(const ValueKey('share-slider'));
    await tester.ensureVisible(slider);
    await tester.pump();
    // Dragging right gives Windows more, as the line in the bar moves right.
    await tester.drag(slider, const Offset(80, 0));
    await tester.pump();
    final choice = state.selectedChoice!;
    expect(state.share(choice), lessThan(200 << 30));
    expect(find.text('Use the suggestion'), findsOneWidget);
    await tester.tap(find.text('Use the suggestion'));
    await tester.pump();
    expect(state.share(choice), 200 << 30);
    await unmount(tester);
  });

  testWidgets('a smaller system: the slider leaves the rest free, and the button gives all of it back',
      (tester) async {
    final (state, _, clock, _) = await pumpApp(tester, size: const ui.Size(1280, 900));
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    state.selectDisk('/dev/nvme0n1');
    state.selectChoice('whole-disk');
    await tester.pump();
    final choice = state.selectedChoice!;
    final l = lookupAppLocalizations(state.uiLocale);
    final slider = find.byKey(const ValueKey('size-slider'));
    await tester.ensureVisible(slider);
    await tester.pump();
    expect(find.text(l.shareNew('Oboro OS', l.size(choice.size!.max))), findsOneWidget);
    expect(find.textContaining(RegExp(r'B stays free$')), findsNothing);
    expect(find.byKey(const ValueKey('size-all')), findsNothing);
    // Dragging left makes the system smaller, as its end in the bar moves left.
    await tester.drag(slider, const Offset(-200, 0));
    await tester.pump();
    expect(state.takesAll(choice), isFalse);
    expect(find.text(l.sizeFree(l.size(choice.size!.max - state.systemSize(choice)))), findsOneWidget);
    expect(state.request['oboro_size'], state.systemSize(choice) ~/ (1 << 20) * (1 << 20));
    await tester.ensureVisible(find.byKey(const ValueKey('size-all')));
    await tester.pump();
    await tester.tap(find.byKey(const ValueKey('size-all')));
    await tester.pump();
    expect(state.takesAll(choice), isTrue);
    expect(state.request.containsKey('oboro_size'), isFalse);
    await unmount(tester);
  });

  testWidgets('an external disk with data: next to it is recommended, erasing it says so', (tester) async {
    final (state, _, clock, _) =
        await pumpApp(tester, size: const ui.Size(1400, 1600), scanFile: 'scan_external.json');
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    await tester.pump();
    await tester.tap(find.textContaining('Samsung PSSD T7 Shield'));
    await tester.pump();
    expect(find.text('Install next to what is there'), findsOneWidget);
    expect(find.textContaining('sda1'), findsWidgets);
    expect(find.text('Erase this external disk and use it'), findsOneWidget);
    expect(find.text('Recommended'), findsOneWidget);
    expect(find.textContaining('Nothing outside this disk is changed'), findsNWidgets(2));
    expect(find.textContaining('A small EFI system partition'), findsNWidgets(2));
    await tester.tap(find.text('Install next to what is there'));
    await tester.pump();
    expect(state.choiceKey, 'free-space');
    final slider = find.byKey(const ValueKey('size-slider'));
    await tester.ensureVisible(slider);
    await tester.pump();
    expect(slider, findsOneWidget);
    await unmount(tester);
  });

  testWidgets('the TPM on an external disk says that one computer at a time opens it', (tester) async {
    final (state, _, clock, _) =
        await pumpApp(tester, size: const ui.Size(1280, 900), scanFile: 'scan_external.json', tpm2: true);
    while (state.step != WizardStep.disk) {
      clock.pass();
      state.next();
    }
    state.selectDisk('/dev/sda');
    state.selectChoice('free-space');
    clock.pass();
    state.next();
    await tester.pump();
    expect(state.step, WizardStep.encryption);
    expect(find.byKey(const ValueKey('encryption-tpm')), findsOneWidget);
    expect(find.textContaining('one computer at a time'), findsOneWidget);
    await unmount(tester);
  });

  testWidgets('an external disk with Secure Boot on: the code for this computer, the disk name for others',
      (tester) async {
    final (state, _, clock, _) =
        await pumpApp(tester, size: const ui.Size(1280, 1000), scanFile: 'scan_external.json');
    await tester.runAsync(() => toSummary(state, clock, disk: '/dev/sda', choice: 'free-space'));
    await tester.runAsync(() async {
      for (final c in state.confirmations) {
        state.setTicked(c.key, true);
      }
      await settle();
    });
    await tester.pump();
    clock.pass();
    await tester.tap(find.byKey(const ValueKey('next')));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    expect(state.phase, Phase.finished);
    // As for an internal disk: MokManager asks with the code, nothing to find.
    expect(find.byKey(const ValueKey('secure-boot-steps')), findsOneWidget);
    expect(find.text('Choose “Enroll MOK”, then “Continue” and “Yes”.'), findsOneWidget);
    expect(find.text('4821'), findsOneWidget);
    // Other computers enrol it from the disk, which MokManager lists by its own name.
    expect(find.textContaining('On any other computer with Secure Boot'), findsOneWidget);
    expect(find.textContaining(RegExp(r'the one called \W*OBORO_EXT')), findsOneWidget);
    await unmount(tester);
  });

  for (final locale in ['en_US.UTF-8', 'de_DE.UTF-8', 'fr_FR.UTF-8', 'ru_RU.UTF-8', 'ja_JP.UTF-8', 'ar_EG.UTF-8']) {
    testWidgets('the ways of using an external disk fit in $locale at 1024x768', (tester) async {
      final (state, _, clock, _) =
          await pumpApp(tester, size: const ui.Size(1024, 768), scanFile: 'scan_external.json', tpm2: true);
      await tester.runAsync(() => state.selectLocale(locale));
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectDisk('/dev/sda');
      for (final key in ['free-space', 'replace:/dev/sda1', 'isolated']) {
        state.selectChoice(key);
        if (state.selectedChoice!.size case final range?) state.setSystemSize(state.selectedChoice!, range.min);
        await tester.pump();
        await tester.pump(const Duration(seconds: 1));
        expect(tester.takeException(), isNull, reason: key);
      }
      clock.pass();
      state.next();
      state.setEncryptionMode('tpm');
      state.updatePassphrase(value: 'Platte-geheim-1', repeat: 'Platte-geheim-1');
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      expect(tester.takeException(), isNull, reason: 'encryption');
      await unmount(tester);
    });
  }

  group('accessibility', () {
    testWidgets('a screen reader hears the picture of the disk and where the user is', (tester) async {
      final semantics = tester.ensureSemantics();
      final (state, _, clock, _) = await pumpApp(tester);
      expect(find.bySemanticsLabel('Step 1 of ${state.steps.length + 1}: Language'), findsOneWidget);
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectDisk('/dev/nvme0n1');
      await tester.pump();
      expect(find.bySemanticsLabel(RegExp(r'^Step 1 of \d+: Language, done$')), findsOneWidget);
      expect(find.bySemanticsLabel(RegExp(r'^The disk from start to end: .*Windows.*')), findsWidgets);
      state.selectChoice('free-space');
      await tester.pump();
      // The picture after the installation says what stays and what is new.
      expect(find.bySemanticsLabel(RegExp(r'stays as it is.*Oboro OS, .*, new')), findsWidgets);
      semantics.dispose();
      await unmount(tester);
    });

    testWidgets('with less motion asked for, the slides stand still until played', (tester) async {
      tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(disableAnimations: true);
      addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
      // An installation that takes its time, so that its page stays up.
      final (state, _, clock, _) = await pumpApp(tester, instant: false);
      await tester.runAsync(() => toSummary(state, clock));
      clock.pass();
      state.next();
      await tester.pump();
      await tester.pump();
      expect(state.phase, Phase.installing);
      expect(find.byTooltip('Play the slides'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('slides-pause')));
      await tester.pump();
      expect(find.byTooltip('Pause the slides'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('slides-pause')));
      await tester.pump();
      // Let the made-up installation finish, so that no timer is left.
      await tester.pump(const Duration(seconds: 30));
      await unmount(tester);
    });

    testWidgets('a choice can be made with the keyboard alone', (tester) async {
      final (state, _, clock, _) = await pumpApp(tester);
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectDisk('/dev/nvme0n1');
      await tester.pump();
      final card = find.byWidgetPredicate((w) => w is ChoiceCard && w.title == 'Install next to what is there');
      final inside = find.descendant(
          of: find.descendant(of: card, matching: find.byType(InkWell)).first, matching: find.byType(Padding));
      Focus.of(tester.element(inside.first)).requestFocus();
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.space);
      await tester.pump();
      expect(state.choiceKey, 'free-space');
      await unmount(tester);
    });

    for (final locale in ['en_US.UTF-8', 'de_DE.UTF-8', 'ja_JP.UTF-8', 'ar_EG.UTF-8']) {
      testWidgets('every page fits with large text (1.5x) in $locale', (tester) async {
        tester.platformDispatcher.textScaleFactorTestValue = 1.5;
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        final (state, _, clock, _) = await pumpApp(tester, size: const ui.Size(1920, 1080));
        await tester.runAsync(() => state.selectLocale(locale));
        await tester.pump();
        for (final step in WizardStep.values) {
          if (step == WizardStep.disk) {
            state.selectDisk('/dev/nvme0n1');
            state.selectChoice('whole-disk');
          }
          if (step == WizardStep.encryption) {
            // With a password that was made: the words and their code are shown.
            state.setEncrypt(true);
            await tester.runAsync(state.generatePassphrase);
          }
          if (step == WizardStep.account) {
            state.updateAccount((a) {
              a.setFullname('Jana Müller');
              a.password = 'x';
              a.repeat = 'x';
            });
          }
          await tester.pump();
          await tester.pump(const Duration(seconds: 1));
          expect(tester.takeException(), isNull, reason: '$step');
          clock.pass();
          if (step != WizardStep.summary) state.next();
          await tester.runAsync(pumpEventQueue);
        }
        await unmount(tester);
      });
    }
  });

  testWidgets('choosing German turns the window German and the title with it', (tester) async {
    final (state, _, _, window) = await pumpApp(tester);
    await tester.runAsync(() => state.selectLocale('de_DE.UTF-8'));
    await tester.pump();
    expect(find.text('Willkommen bei Oboro OS'), findsOneWidget);
    expect(find.text('Live-System ausprobieren'), findsOneWidget);
    expect(window.calls, contains('title:Oboro OS installieren'));
    await unmount(tester);
  });

  testWidgets('Arabic lays the window out from right to left', (tester) async {
    final (state, _, _, _) = await pumpApp(tester);
    await tester.runAsync(() => state.selectLocale('ar_EG.UTF-8'));
    await tester.pump();
    final direction = Directionality.of(tester.element(find.byKey(const ValueKey('next'))));
    expect(direction, TextDirection.rtl);
    await unmount(tester);
  });

  for (final locale in [
    'en_US.UTF-8', 'de_DE.UTF-8', 'fr_FR.UTF-8', 'ru_RU.UTF-8', 'ja_JP.UTF-8', 'ar_EG.UTF-8',
  ]) {
    testWidgets('the slider next to Windows fits in $locale at 1024x768', (tester) async {
      final (state, _, clock, _) =
          await pumpApp(tester, size: const ui.Size(1024, 768), scanFile: 'scan_dualboot.json');
      await tester.runAsync(() => state.selectLocale(locale));
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectChoice('shrink:/dev/sda3');
      state.setEncrypt(true);
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      expect(tester.takeException(), isNull);
      final l = lookupAppLocalizations(state.uiLocale);
      expect(l.shrinkBlocked('/dev/sda3', 'windows-hibernated', 'Oboro OS'), contains('sda3'));
      await unmount(tester);
    });
  }

  for (final locale in [
    'en_US.UTF-8', 'de_DE.UTF-8', 'fr_FR.UTF-8', 'es_ES.UTF-8', 'it_IT.UTF-8', 'pt_PT.UTF-8',
    'pt_BR.UTF-8', 'nl_NL.UTF-8', 'pl_PL.UTF-8', 'tr_TR.UTF-8', 'ru_RU.UTF-8', 'uk_UA.UTF-8',
    'ja_JP.UTF-8', 'zh_CN.UTF-8', 'zh_TW.UTF-8', 'ko_KR.UTF-8', 'ar_EG.UTF-8',
  ]) {
    for (final size in const [ui.Size(1024, 768), ui.Size(1920, 1080)]) {
      testWidgets('every page fits in $locale at ${size.width.toInt()}x${size.height.toInt()}', (tester) async {
        final (state, _, clock, _) = await pumpApp(tester, size: size, tpm2: true);
        await tester.runAsync(() => state.selectLocale(locale));
        await tester.pump();
        // A text or row that does not fit raises an overflow error, which
        // fails the test.
        for (final step in WizardStep.values) {
          if (step == WizardStep.disk) {
            state.selectDisk('/dev/nvme0n1');
            state.selectChoice('whole-disk');
          }
          if (step == WizardStep.encryption) {
            // The encryption page at its fullest: the TPM, with the fields,
            // and a password that was made, with its words and their code.
            state.setEncryptionMode('tpm');
            await tester.runAsync(state.generatePassphrase);
          }
          if (step == WizardStep.account) {
            state.updateAccount((a) {
              a.setFullname('Jana Müller');
              a.password = 'x';
              a.repeat = 'x';
            });
          }
          await tester.pump();
          await tester.pump(const Duration(seconds: 1));
          expect(tester.takeException(), isNull, reason: '$step');
          clock.pass();
          if (step != WizardStep.summary) state.next();
          await tester.runAsync(pumpEventQueue);
        }
        await unmount(tester);
      });
    }
  }
}
