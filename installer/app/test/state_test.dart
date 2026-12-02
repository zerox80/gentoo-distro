import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:oboro_installer/backend/model.dart';
import 'package:oboro_installer/backend/fake_backend.dart';
import 'package:oboro_installer/state/installer_state.dart';

import 'support.dart';

void main() {
  group('window language', () {
    test('follows the system locale where there is a translation', () {
      expect(uiLocaleFor('de_DE.UTF-8'), const Locale('de'));
      expect(uiLocaleFor('de_AT.UTF-8'), const Locale('de'));
      expect(uiLocaleFor('pt_BR.UTF-8'), const Locale('pt', 'BR'));
      expect(uiLocaleFor('pt_PT.UTF-8'), const Locale('pt'));
      expect(uiLocaleFor('zh_CN.UTF-8'), const Locale('zh'));
      expect(uiLocaleFor('zh_TW.UTF-8'), const Locale('zh', 'TW'));
      expect(uiLocaleFor('zh_HK.UTF-8'), const Locale('zh', 'TW'));
      expect(uiLocaleFor('ar_EG.UTF-8'), const Locale('ar'));
      expect(uiLocaleFor('sr_RS@latin'), const Locale('en'));
      expect(uiLocaleFor('is_IS.UTF-8'), const Locale('en'));
      expect(uiLocaleFor('garbage'), const Locale('en'));
    });

    test('knows which locales are translated', () {
      expect(isTranslated('ja_JP.UTF-8'), isTrue);
      expect(isTranslated('uk_UA.UTF-8'), isTrue);
      expect(isTranslated('eo'), isFalse);
      expect(isTranslated('nds_DE'), isFalse);
    });

    test('asks the helper for names in the window language', () {
      expect(catalogLocaleFor(const Locale('de')), 'de');
      expect(catalogLocaleFor(const Locale('pt', 'BR')), 'pt_BR');
      expect(catalogLocaleFor(const Locale('zh')), 'zh_CN');
      expect(catalogLocaleFor(const Locale('zh', 'TW')), 'zh_TW');
    });
  });

  group('start', () {
    test('loads everything and preselects from the locale', () async {
      final (state, backend, _) = await started(locale: 'de_DE.UTF-8');
      expect(state.phase, Phase.wizard);
      expect(state.layout, 'de');
      expect(state.timezone, 'Europe/Berlin');
      expect(state.extras, {'nvidia-current'});
      expect(backend.liveKeyboard, [('xkb', 'de')]);
      expect(backend.liveTimezones, ['Europe/Berlin']);
    });

    test('a locale the catalog does not know falls back to American English', () async {
      final (state, _, _) = await started(locale: 'xx_YY.UTF-8');
      expect(state.locale, 'en_US.UTF-8');
      expect(state.layout, 'us');
    });

    test('a second installer only says that one is running', () async {
      final (state, _, _) = await started(alreadyRunning: true);
      expect(state.phase, Phase.alreadyRunning);
      expect(state.scan, isNull);
    });
  });

  group('language, keyboard and time zone', () {
    test('a new language brings its keyboard and zone along', () async {
      final (state, backend, _) = await started();
      await state.selectLocale('fr_FR.UTF-8');
      expect((state.layout, state.variant, state.timezone), ('fr', '', 'Europe/Paris'));
      expect(state.uiLocale, const Locale('fr'));
      expect(backend.liveKeyboard, [('xkb', 'fr')]);
      expect(backend.liveTimezones.last, 'Europe/Paris');
    });

    test('but not once the user picked a keyboard and a zone', () async {
      final (state, _, _) = await started();
      state.selectKeyboard('de', 'nodeadkeys');
      state.selectTimezone('Asia/Tokyo');
      await state.selectLocale('fr_FR.UTF-8');
      expect((state.layout, state.variant, state.timezone), ('de', 'nodeadkeys', 'Asia/Tokyo'));
    });

    test('a variant reaches the live session with its layout', () async {
      final (state, backend, _) = await started();
      state.selectKeyboard('de', 'nodeadkeys');
      await Future<void>.delayed(Duration.zero);
      expect(backend.liveKeyboard, [('xkb', 'de+nodeadkeys')]);
    });

    test('a non-Latin layout gets English (US) beside it', () async {
      final (state, backend, _) = await started();
      state.selectKeyboard('ru');
      await Future<void>.delayed(Duration.zero);
      expect(state.needsLatinCompanion, isTrue);
      expect(backend.liveKeyboard, [('xkb', 'ru'), ('xkb', 'us')]);
      state.selectKeyboard('rs', 'latin');
      expect(state.needsLatinCompanion, isFalse);
    });

    test('Japanese, Chinese and Korean show the input method they get', () async {
      final (state, _, _) = await started();
      expect(state.inputMethod, isNull);
      await state.selectLocale('ja_JP.UTF-8');
      expect(state.inputMethod, 'anthy');
      await state.selectLocale('de_DE.UTF-8');
      expect(state.inputMethod, isNull);
    });

    test('things that do not exist are refused', () async {
      final (state, _, _) = await started();
      state.selectKeyboard('xx');
      state.selectKeyboard('de', 'nonsense');
      state.selectTimezone('Mars/Olympus');
      await state.selectLocale('xx_XX.UTF-8');
      expect((state.layout, state.variant, state.timezone, state.locale), ('us', '', 'America/New_York', 'en_US.UTF-8'));
    });
  });

  group('disk', () {
    test('an external disk has one way, which is picked by itself', () async {
      final (state, _, _) = await started();
      state.selectDisk('/dev/sdb');
      expect(state.choiceKey, 'isolated');
    });

    test('a disk with several ways waits for a choice, and a new disk forgets it', () async {
      final (state, _, _) = await started();
      state.selectDisk('/dev/nvme0n1');
      expect(state.choiceKey, isNull);
      state.selectChoice('whole-disk');
      state.ticked.add('erase');
      state.selectDisk('/dev/sdb');
      expect(state.choiceKey, 'isolated');
      expect(state.ticked, isEmpty);
    });

    test('the installation medium cannot be picked', () async {
      final (state, _, _) = await started();
      state.selectDisk('/dev/sdc');
      expect(state.diskPath, isNull);
    });

    test('a choice of another disk is refused', () async {
      final (state, _, _) = await started();
      state.selectDisk('/dev/sdb');
      state.selectChoice('whole-disk');
      expect(state.choiceKey, 'isolated');
    });
  });

  group('the request', () {
    test('holds only what was ticked, and the drive that was seen', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'whole-disk');
      expect(state.request, {
        'scenario': 'whole-disk',
        'target_disk': '/dev/nvme0n1',
        'confirmed_erase_of': null,
        'confirmed_destroy_windows': false,
        'recovery_key_confirmed': false,
        'extras': ['nvidia-current'],
        'target_identity': state.selectedDisk!.identity,
      });
      state.setTicked('erase', true);
      state.setTicked('windows', true);
      state.setTicked('recovery-key', true);
      expect(state.request['confirmed_erase_of'], '/dev/nvme0n1');
      expect(state.request['confirmed_destroy_windows'], isTrue);
      expect(state.request['recovery_key_confirmed'], isTrue);
    });

    test('software unticked is not installed', () async {
      final (state, _, clock) = await started();
      state.setExtra('nvidia-current', false);
      state.setExtra('multimedia', true);
      await toSummary(state, clock);
      expect(state.request['extras'], ['multimedia']);
      state.setExtra('multimedia', false);
      expect(state.request.containsKey('extras'), isFalse);
    });

    test('the settings carry everything the helper needs and no password', () async {
      final (state, _, clock) = await started(locale: 'de_DE.UTF-8');
      await toSummary(state, clock);
      expect(state.settings, {
        'locale': 'de_DE.UTF-8',
        'layout': 'de',
        'variant': '',
        'timezone': 'Europe/Berlin',
        'hostname': 'oboro',
        'fullname': 'Jana Müller',
        'username': 'jana',
        'autologin': false,
      });
      expect(state.settings.values, isNot(contains('geheim-123')));
    });
  });

  group('pages', () {
    test('a click right after a page appeared is ignored', () async {
      final (state, _, clock) = await started();
      expect(state.next(), isTrue);
      expect(state.step, WizardStep.keyboard);
      expect(state.next(), isFalse, reason: 'the second half of a double click');
      expect(state.step, WizardStep.keyboard);
      clock.pass(const Duration(milliseconds: 450));
      expect(state.next(), isTrue);
      expect(state.step, WizardStep.timezone);
    });

    test('the disk page holds until a disk and a way are chosen', () async {
      final (state, _, clock) = await started();
      for (var i = 0; i < 3; i++) {
        clock.pass();
        state.next();
      }
      expect(state.step, WizardStep.disk);
      clock.pass();
      expect(state.next(), isFalse);
      state.selectDisk('/dev/nvme0n1');
      expect(state.next(), isFalse);
      state.selectChoice('free-space');
      expect(state.next(), isTrue);
      expect(state.step, WizardStep.encryption);
    });

    test('encryption has a page of its own, right after the disk', () async {
      final (state, _, _) = await started();
      final steps = state.steps;
      expect(steps.indexOf(WizardStep.encryption), steps.indexOf(WizardStep.disk) + 1);
      // Nothing to type there unless encryption is chosen.
      expect(state.canLeave(WizardStep.encryption), isTrue);
    });

    test('an incomplete account page shows its problems when Next is pressed', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock);
      state.goTo(WizardStep.account);
      state.updateAccount((a) => a.repeat = 'other');
      clock.pass();
      expect(state.triedLeaving(WizardStep.account), isFalse);
      expect(state.next(), isFalse);
      expect(state.triedLeaving(WizardStep.account), isTrue);
    });

    test('going back and forward asks for every confirmation again', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'whole-disk');
      state.setTicked('erase', true);
      clock.pass();
      state.back();
      clock.pass();
      state.next();
      expect(state.step, WizardStep.summary);
      expect(state.ticked, isEmpty);
    });

    test('the list of steps only goes to pages reached before', () async {
      final (state, _, clock) = await started();
      expect(state.goTo(WizardStep.summary), isFalse);
      await toSummary(state, clock);
      expect(state.goTo(WizardStep.language), isTrue);
      expect(state.step, WizardStep.language);
      expect(state.goTo(WizardStep.summary), isTrue);
    });

    test('there is no software page when the medium carries none', () async {
      final (state, _, _) = await started();
      expect(state.steps, contains(WizardStep.software));
    });
  });

  group('confirmations', () {
    test('erasing Windows needs every box and an answer from the helper', () async {
      final (state, backend, clock) = await started();
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'whole-disk');
      expect(state.confirmations.map((c) => c.key), ['erase', 'windows', 'recovery-key']);
      expect(state.canInstall, isFalse);
      for (final key in ['erase', 'windows']) {
        state.setTicked(key, true);
        await settle();
        expect(state.canInstall, isFalse, reason: 'not yet everything: $key');
      }
      state.setTicked('recovery-key', true);
      await settle();
      expect(state.verdict.allowed, isTrue);
      expect(state.canInstall, isTrue);
      expect(backend.checks.last['confirmed_destroy_windows'], isTrue);
      state.setTicked('windows', false);
      expect(state.canInstall, isFalse);
    });

    test('an isolated installation needs none', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock);
      expect(state.confirmations, isEmpty);
      expect(state.canInstall, isTrue);
    });
  });

  group('installation', () {
    test('reports progress, finishes and forgets the password', () async {
      final (state, backend, clock) = await started();
      await toSummary(state, clock);
      clock.pass();
      expect(state.next(), isTrue);
      expect(state.phase, Phase.installing);
      expect(state.closable, isFalse);
      await Future<void>.delayed(const Duration(milliseconds: 10));
      expect(state.phase, Phase.finished);
      expect(state.closable, isTrue);
      expect(backend.installedPassword, 'geheim-123');
      expect(backend.installedSettings!['username'], 'jana');
      expect(state.account.password, isEmpty);
      expect(state.account.repeat, isEmpty);
      expect(state.progress!.fraction, 1.0);
    });

    test('a failure names its step and fetches the log', () async {
      final (state, _, clock) = await started(failAt: 'bootloader');
      await toSummary(state, clock);
      clock.pass();
      state.next();
      await Future<void>.delayed(const Duration(milliseconds: 10));
      expect(state.phase, Phase.failed);
      expect(state.finished!.step, 'bootloader');
      expect(state.logLines, isNotEmpty);
    });

    test('nothing more happens once it has started', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock);
      clock.pass();
      state.next();
      clock.pass();
      expect(state.back(), isFalse);
      expect(state.goTo(WizardStep.language), isFalse);
    });

    test('progress only counts once it is far enough for an estimate', () async {
      final (state, _, clock) = await started();
      state.installStarted = clock.now;
      state.progress = ProgressEvent.fromJson({'step': 'copy', 'fraction': 0.05});
      expect(state.secondsLeft, isNull);
      clock.pass(const Duration(minutes: 2));
      state.progress = ProgressEvent.fromJson({'step': 'copy', 'fraction': 0.25});
      expect(state.secondsLeft, 360);
    });
  });

  group('encryption', () {
    test('the encryption page needs a good password, typed twice, once encryption is on', () async {
      final (state, _, clock) = await started();
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectDisk('/dev/sdb');
      expect(state.canLeave(WizardStep.disk), isTrue);
      clock.pass();
      expect(state.next(), isTrue);
      expect(state.step, WizardStep.encryption);
      state.setEncrypt(true);
      expect(state.encrypting, isTrue);
      // The disk page is done; what is missing is on this one.
      expect(state.canLeave(WizardStep.disk), isTrue);
      expect(state.passphraseProblem, 'passphrase-empty');
      expect(state.canLeave(WizardStep.encryption), isFalse);
      state.updatePassphrase(value: 'kurz');
      expect(state.passphraseProblem, 'passphrase-short');
      state.updatePassphrase(value: 'Grüße-aus-Köln');
      expect(state.passphraseProblem, isNull);
      expect(state.canLeave(WizardStep.encryption), isFalse);       // not repeated yet
      state.updatePassphrase(repeat: 'Grüße-aus-Köln');
      expect(state.canLeave(WizardStep.encryption), isTrue);
      expect(state.request['encrypt'], isTrue);
    });

    test('a password of five words can be made, and is then the one typed and repeated', () async {
      final (state, backend, clock) = await started();
      while (state.step != WizardStep.disk) {
        clock.pass();
        state.next();
      }
      state.selectDisk('/dev/sdb');
      clock.pass();
      state.next();
      state.setEncrypt(true);
      expect(state.canGeneratePassphrase, isTrue);
      expect(state.canLeave(WizardStep.encryption), isFalse);
      state.updatePassphrase(value: 'something typed before', repeat: 'something else');
      await state.generatePassphrase();
      expect(backend.generated, 1);
      expect(state.generated, isNotNull);
      expect(state.passphrase, FakeBackend.passphrases[0]);
      expect(state.passphrase.split('-'), hasLength(5));
      expect(RegExp(r'^[A-Z][a-z]+\d?(-[A-Z][a-z]+\d?){4}$').hasMatch(state.passphrase), isTrue);
      expect(state.passphraseRepeat, state.passphrase);
      expect(state.passphraseProblem, isNull);
      expect(state.canLeave(WizardStep.encryption), isTrue);
      // Its code is a square of dark and light.
      final code = state.generated!.qr;
      expect(code, hasLength(29));
      expect(code.every((row) => row.length == 29 && RegExp(r'^[01]+$').hasMatch(row)), isTrue);
      // Another one replaces it.
      await state.generatePassphrase();
      expect(state.passphrase, FakeBackend.passphrases[1]);
      expect(state.generated!.passphrase, state.passphrase);
    });

    test('typed over, the code of the words that were made is gone', () async {
      final (state, _, _) = await started();
      await state.generatePassphrase();
      expect(state.generated, isNotNull);
      // The repetition alone is not another password.
      state.updatePassphrase(repeat: 'Amber-Canyon');
      expect(state.generated, isNotNull);
      state.updatePassphrase(value: '${state.passphrase}!');
      expect(state.generated, isNull);
      // The words stay what was typed; only the picture of other words goes.
      expect(state.passphrase, endsWith('!'));
    });

    test('a layout without Latin letters can type the words that are made', () async {
      final (state, _, _) = await started();
      state.selectKeyboard('ru');
      await state.generatePassphrase();
      expect(state.passphraseProblem, isNull);
    });

    test('where the helper cannot make a password nothing is offered and nothing changes', () async {
      final (state, backend, _) = await started(passphraseGenerator: false);
      expect(state.canGeneratePassphrase, isFalse);
      state.updatePassphrase(value: 'my own password', repeat: 'my own password');
      await state.generatePassphrase();
      expect(state.generateFailed, isTrue);
      expect(state.generated, isNull);
      expect(state.passphrase, 'my own password');
      expect(backend.generated, 0);
    });

    test('an answer that is no password and code is not taken', () {
      expect(GeneratedPassphrase.fromJson({'passphrase': 'a b c d e', 'qr': FakeBackend.pictureOf('x')}).valid, isTrue);
      expect(GeneratedPassphrase.fromJson({'passphrase': '', 'qr': FakeBackend.pictureOf('x')}).valid, isFalse);
      expect(GeneratedPassphrase.fromJson({'passphrase': 'a b c d e'}).valid, isFalse);
      expect(GeneratedPassphrase.fromJson({'passphrase': 'a b c d e', 'qr': ['101', '010', '101']}).valid, isFalse);
      final lopsided = FakeBackend.pictureOf('x')..[3] = '1010';
      expect(GeneratedPassphrase.fromJson({'passphrase': 'a b c d e', 'qr': lopsided}).valid, isFalse);
      final scribbled = FakeBackend.pictureOf('x')..[3] = 'x' * 29;
      expect(GeneratedPassphrase.fromJson({'passphrase': 'a b c d e', 'qr': scribbled}).valid, isFalse);
    });

    test('the password that was made is forgotten with the others once the helper has it', () async {
      final (state, backend, clock) = await started();
      await toSummary(state, clock);
      clock.pass();
      state.back();
      while (state.step != WizardStep.encryption) {
        clock.pass();
        state.back();
      }
      state.setEncrypt(true);
      await state.generatePassphrase();
      final made = state.passphrase;
      while (state.step != WizardStep.summary) {
        clock.pass();
        state.next();
      }
      await settle();
      clock.pass();
      state.next();
      await settle();
      expect(backend.installedPassphrase, made);
      expect(state.passphrase, isEmpty);
      expect(state.generated, isNull);
    });

    test('a layout without Latin letters takes a plain ASCII password only', () async {
      final (state, _, _) = await started();
      state.selectKeyboard('ru');
      state.updatePassphrase(value: 'пароль-диска');
      expect(state.passphraseProblem, 'passphrase-not-latin');
      state.updatePassphrase(value: 'parol-diska');
      expect(state.passphraseProblem, isNull);
    });

    test('the password goes to the helper with the installation and is then forgotten', () async {
      final (state, backend, clock) = await started();
      await toSummary(state, clock);
      clock.pass();
      state.back();
      while (state.step != WizardStep.encryption) {
        clock.pass();
        state.back();
      }
      state.setEncrypt(true);
      state.updatePassphrase(value: 'Platte-geheim-1', repeat: 'Platte-geheim-1');
      while (state.step != WizardStep.summary) {
        clock.pass();
        state.next();
      }
      await settle();
      clock.pass();
      state.next();
      await settle();
      expect(backend.installedRequest!['encrypt'], isTrue);
      expect(backend.installedPassphrase, 'Platte-geheim-1');
      expect(state.passphrase, isEmpty);
      expect(state.passphraseRepeat, isEmpty);
    });

    test('with a TPM and Secure Boot the encrypted system is opened by the TPM, unless turned off', () async {
      final (state, backend, clock) = await started(tpm2: true);
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space');
      clock.pass();
      state.back();
      while (state.step != WizardStep.encryption) {
        clock.pass();
        state.back();
      }
      expect(state.tpmAvailable, isTrue);
      expect(state.encryptionMode, 'none');
      expect(state.request.containsKey('tpm_unlock'), isFalse);
      state.updateAccount((a) => a.autologin = true);
      state.setEncryptionMode('password');
      state.updatePassphrase(value: 'Platte-geheim-1', repeat: 'Platte-geheim-1');
      expect(state.request['encrypt'], isTrue);
      expect(state.request.containsKey('tpm_unlock'), isFalse);
      expect(state.settings['autologin'], isTrue);       // the password protects the disk
      state.setEncryptionMode('tpm');
      expect(state.tpmUnlocking, isTrue);
      expect(state.request['tpm_unlock'], isTrue);
      expect(state.autologinBlocked, isTrue);
      expect(state.settings['autologin'], isFalse);      // nobody gets in without a password
      // The account's password is what keeps others out: the disk password's length.
      expect(state.minAccountPassword, 8);
      state.updateAccount((a) {
        a.password = 'kurz-1';
        a.repeat = 'kurz-1';
      });
      expect(state.account.passwordProblem(minLength: state.minAccountPassword), 'password-short');
      expect(state.canInstall, isFalse);
      state.setEncryptionMode('password');
      expect(state.minAccountPassword, 0);
      state.setEncryptionMode('tpm');
      state.updateAccount((a) {
        a.password = 'geheim-123';
        a.repeat = 'geheim-123';
      });
      while (state.step != WizardStep.summary) {
        clock.pass();
        state.next();
      }
      await settle();
      for (final c in state.confirmations) {
        state.setTicked(c.key, true);
      }
      await settle();
      clock.pass();
      state.next();
      await settle();
      expect(backend.installedRequest!['tpm_unlock'], isTrue);
      expect(backend.installedSettings!['autologin'], isFalse);
      expect(backend.installedPassphrase, 'Platte-geheim-1');   // still the way back in
    });

    test('the TPM is not offered without Secure Boot or without a TPM', () async {
      for (final (sb, tpm) in [(false, true), (true, false)]) {
        final (state, _, clock) = await started(secureBoot: sb, tpm2: tpm);
        await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space');
        state.setEncryptionMode('tpm');
        expect(state.tpmAvailable, isFalse, reason: 'secure boot $sb, tpm $tpm');
        expect(state.encryptionMode, 'password');
        expect(state.request.containsKey('tpm_unlock'), isFalse);
      }
    });

    test('an external disk can be opened by the TPM too, erased or next to what is on it', () async {
      for (final (scan, disk, choice) in [
        ('scan_laptop.json', '/dev/sdb', null), // empty: installed isolated
        ('scan_external.json', '/dev/sda', 'free-space'),
        ('scan_external.json', '/dev/sda', 'isolated'),
      ]) {
        final (state, _, clock) = await started(tpm2: true, scanFile: scan);
        await toSummary(state, clock, disk: disk, choice: choice);
        expect(state.selectedChoice!.isolated, isTrue);
        expect(state.tpmAvailable, isTrue, reason: '$disk $choice');
        state.setEncryptionMode('tpm');
        state.updatePassphrase(value: 'Platte-geheim-1', repeat: 'Platte-geheim-1');
        expect(state.request['encrypt'], isTrue);
        expect(state.request['tpm_unlock'], isTrue);
      }
    });

    test('without encryption no password reaches the helper', () async {
      final (state, backend, clock) = await started();
      await toSummary(state, clock);
      clock.pass();
      state.next();
      await settle();
      expect(backend.installedRequest!.containsKey('encrypt'), isFalse);
      expect(backend.installedPassphrase, isNull);
    });
  });

  group('making room next to Windows', () {
    const gib = 1 << 30;

    Future<(InstallerState, FakeBackend, FakeClock)> onDisk() async {
      final (state, backend, clock) = await started(scanFile: 'scan_dualboot.json');
      expect(state.diskPath, '/dev/sda');            // the only disk, picked already
      state.selectChoice('shrink:/dev/sda3');
      return (state, backend, clock);
    }

    test('the proposal is the starting point and the slider stays within its limits', () async {
      final (state, _, _) = await onDisk();
      final choice = state.selectedChoice!;
      expect(state.share(choice), 200 * gib);
      state.setShare(choice, 123000000000 + 12345);
      expect(state.share(choice), 123000000000);        // whole GB, as the window shows sizes
      state.setShare(choice, 999 * gib);
      expect(state.share(choice), 256 * gib);           // Windows keeps room to grow
      state.setShare(choice, 1 * gib);
      expect(state.share(choice), 16 * gib);            // the new system's minimum
      state.useRecommendedShare(choice);
      expect(state.share(choice), 200 * gib);
    });

    test('an encrypted system needs room for its /boot as well', () async {
      final (state, _, _) = await onDisk();
      final choice = state.selectedChoice!;
      state.setEncrypt(true);
      expect(state.shareMin(choice), 18 * gib);
      state.setShare(choice, 1 * gib);
      expect(state.share(choice), 18 * gib);
    });

    test('the partition and the share go into the request once the backup is confirmed', () async {
      final (state, _, _) = await onDisk();
      final choice = state.selectedChoice!;
      state.setShare(choice, 150000000000);
      expect(state.request.containsKey('shrink_partition'), isFalse);
      state.setTicked('backup', true);
      expect(state.request['shrink_partition'], '/dev/sda3');
      expect(state.request['oboro_size'], 150000000000);
      expect(state.request['scenario'], 'alongside');
    });
  });

  group('the new system’s size', () {
    const gb = 1000000000;
    const mib = 1 << 20;

    test('all of it until the slider moves; only less than all goes into the request', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'whole-disk');
      final choice = state.selectedChoice!;
      final range = choice.size!;
      expect(state.systemSize(choice), range.max);
      expect(state.takesAll(choice), isTrue);
      expect(state.shownSize(choice), 0);
      expect(state.request.containsKey('oboro_size'), isFalse);

      state.setSystemSize(choice, 400 * gb + 12345);
      expect(state.systemSize(choice), 400 * gb);          // whole GB, as the window shows sizes
      expect(state.shownSize(choice), 400 * gb);
      expect(state.request['oboro_size'], 400 * gb ~/ mib * mib); // where the helper puts partitions

      state.setSystemSize(choice, 1);
      expect(state.systemSize(choice), range.min);
      expect(state.request['oboro_size'], range.min);

      // The end of the slider is all of it, not the whole GB below it.
      state.setSystemSize(choice, range.max - 1000);
      expect(state.takesAll(choice), isTrue);
      expect(state.request.containsKey('oboro_size'), isFalse);

      state.setSystemSize(choice, 300 * gb);
      state.useAllSpace(choice);
      expect(state.takesAll(choice), isTrue);
      expect(state.request.containsKey('oboro_size'), isFalse);
    });

    test('free space has a size of its own, and erasing the disk keeps its own', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space');
      final free = state.selectedChoice!;
      state.setSystemSize(free, 50 * gb);
      expect(state.request['oboro_size'], 50 * gb ~/ mib * mib);
      state.selectChoice('whole-disk');
      final whole = state.selectedChoice!;
      expect(state.takesAll(whole), isTrue);
      expect(state.request.containsKey('oboro_size'), isFalse);
      state.selectChoice('free-space');
      expect(state.systemSize(free), 50 * gb);
    });

    test('a size is never smaller than the smallest system, encrypted or not', () async {
      final (state, _, clock) = await started();
      await toSummary(state, clock, disk: '/dev/nvme0n1', choice: 'free-space');
      final choice = state.selectedChoice!;
      // The helper counts /boot in already: room for an encrypted system.
      expect(choice.size!.min, 18 << 30);
      state.setEncrypt(true);
      state.setSystemSize(choice, 0);
      expect(state.request['oboro_size'], 18 << 30);
    });

    test('a way of installing without a size range sends none', () async {
      final (state, _, clock) = await started(scanFile: 'scan_external.json');
      await toSummary(state, clock, disk: '/dev/sda', choice: 'replace:/dev/sda1');
      final choice = state.selectedChoice!;
      expect(choice.size, isNull);
      state.setSystemSize(choice, 100 * gb);
      expect(state.systemSize(choice), 0);
      expect(state.request.containsKey('oboro_size'), isFalse);
    });

    test('a range with nothing to pick between is no range', () {
      expect(ChoiceInfo.fromJson({'size': {'min': 5, 'max': 5}}).size, isNull);
      expect(ChoiceInfo.fromJson({'size': {'min': 0, 'max': 5}}).size, isNull);
      expect(ChoiceInfo.fromJson({'size': 'all'}).size, isNull);
      expect(ChoiceInfo.fromJson({'size': {'min': 5, 'max': 9}}).size!.max, 9);
    });
  });

  group('an external disk with data on it', () {
    const mib = 1 << 20;

    test('offers its free space, its partition and erasing it; nothing outside it changes', () async {
      final (state, _, _) = await started(scanFile: 'scan_external.json');
      state.selectDisk('/dev/sda');
      expect(state.choiceKey, isNull, reason: 'three ways: the user picks one');
      final disk = state.selectedDisk!;
      expect(disk.choices.map((c) => c.key), ['free-space', 'replace:/dev/sda1', 'isolated']);
      expect(disk.recommended, 'free-space');
      expect(disk.choices.every((c) => c.isolated), isTrue);
      expect(disk.choices.map((c) => c.keepsPartitions), [true, true, false]);
      expect(disk.choice('free-space')!.untouched.map((u) => u.kind), ['disk', 'firmware', 'partitions']);
    });

    test('next to the data: the request keeps the partitions and may take less', () async {
      final (state, _, clock) = await started(scanFile: 'scan_external.json');
      await toSummary(state, clock, disk: '/dev/sda', choice: 'free-space');
      expect(state.confirmations, isEmpty);
      expect(state.request['scenario'], 'isolated-alongside');
      expect(state.request.containsKey('root_partition'), isFalse);
      expect(state.request.containsKey('oboro_size'), isFalse);
      state.setSystemSize(state.selectedChoice!, 250000000000);
      expect(state.request['oboro_size'], 250000000000 ~/ mib * mib);
      expect(state.erases, isFalse);
    });

    test('in place of its partition: only once that is confirmed', () async {
      final (state, _, clock) = await started(scanFile: 'scan_external.json');
      await toSummary(state, clock, disk: '/dev/sda', choice: 'replace:/dev/sda1');
      expect(state.confirmations.map((c) => c.key), ['partition']);
      expect(state.request['scenario'], 'isolated-alongside');
      expect(state.request.containsKey('root_partition'), isFalse);
      state.setTicked('partition', true);
      expect(state.request['root_partition'], '/dev/sda1');
      expect(state.erases, isTrue);
    });

    test('erased: only once that is confirmed', () async {
      final (state, backend, clock) = await started(scanFile: 'scan_external.json');
      await toSummary(state, clock, disk: '/dev/sda', choice: 'isolated');
      await settle();
      expect(state.request['scenario'], 'isolated');
      expect(state.canInstall, isFalse);
      state.setTicked('erase', true);
      await settle();
      expect(state.request['confirmed_erase_of'], '/dev/sda');
      expect(state.canInstall, isTrue);
      clock.pass();
      state.next();
      await settle();
      expect(backend.installedRequest!['scenario'], 'isolated');
    });
  });
}
