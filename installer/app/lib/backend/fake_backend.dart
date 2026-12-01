import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'backend.dart';
import 'model.dart';

/// A made-up machine for the widget tests: catalogs and a disk scan as the
/// real helper prints them (test/fixtures, made from the live system's data),
/// and an installation that only pretends.
class FakeBackend implements Backend {
  FakeBackend({
    required this.fixtures,
    this.alreadyRunning = false,
    this.failAt,
    this.taken = const {'root', 'live', 'wheel', 'audio', 'video', 'users', 'gdm'},
    this.instant = true,
    this.secureBoot = true,
    this.tpm2 = false,
    this.scanFile = 'scan_laptop.json',
  });

  /// The machine's disks, as the helper describes them (a file in [fixtures]).
  final String scanFile;

  /// Directory with `catalog_<locale>.json` and `scan_laptop.json`.
  final Directory fixtures;
  final bool alreadyRunning;

  /// The step an installation fails in, or null for one that succeeds.
  final String? failAt;
  final Set<String> taken;

  /// Without pauses between progress reports.
  final bool instant;

  /// Whether the made-up computer runs with Secure Boot on.
  final bool secureBoot;

  /// Whether it has a TPM 2.0.
  final bool tpm2;

  /// The code MokManager would ask for at the first start.
  static const enrolCode = '48219930';

  final _events = StreamController<InstallEvent>.broadcast();
  final List<(String, String)> liveKeyboard = [];
  final List<String> liveTimezones = [];
  final List<Json> checks = [];
  Json? installedRequest;
  Json? installedSettings;
  String? installedPassword;
  String? installedPassphrase;
  bool poweredOff = false;
  bool closed = false;

  Json _read(String name) => (jsonDecode(File('${fixtures.path}/$name').readAsStringSync()) as Map).cast();

  @override
  Future<Hello> hello() async => Hello.fromJson({
        'already_running': alreadyRunning,
        'distro_name': 'Oboro OS',
        'distro_version': '0.6',
        'firmware': 'uefi',
        'secure_boot': secureBoot,
        'tpm2': tpm2,
        'ram_bytes': 8 << 30,
        'taken_names': taken.toList(),
      });

  @override
  Future<Catalog> catalog(String uiLocale) async {
    final base = uiLocale.split('.').first;
    final language = base.split('_').first;
    final files = fixtures.listSync().whereType<File>().map((f) => f.uri.pathSegments.last).toList();
    for (final name in [
      'catalog_$base.json',
      ...files.where((n) => n.startsWith('catalog_${language}_') || n == 'catalog_$language.json'),
      'catalog_en_US.json',
    ]) {
      if (files.contains(name)) return Catalog.fromJson(_read(name));
    }
    throw BackendError('no-catalog', uiLocale);
  }

  @override
  Future<ScanResult> scan() async => ScanResult.fromJson(_read(scanFile));

  @override
  Future<Verdict> check(Json request) async {
    checks.add(request);
    // As diskguard judges the laptop: Windows with BitLocker on the internal
    // disk. Erasing needs every confirmation; the recovery key is always
    // asked for when the internal disk is touched.
    final blockers = <Json>[];
    final warnings = <Json>[];
    final internal = request['target_disk'] == '/dev/nvme0n1';
    if (internal) {
      warnings.add({'code': 'bitlocker-present', 'detail': ''});
      if (request['recovery_key_confirmed'] != true) {
        blockers.add({'code': 'bitlocker-key-unconfirmed', 'detail': ''});
      }
      if (request['scenario'] == 'whole-disk') {
        if (request['confirmed_erase_of'] != '/dev/nvme0n1') {
          blockers.add({'code': 'erase-not-confirmed', 'detail': ''});
        }
        if (request['confirmed_destroy_windows'] != true) {
          blockers.add({'code': 'windows-would-be-destroyed', 'detail': ''});
        }
      }
      if (request['scenario'] == 'alongside') {
        warnings.add({'code': 'bitlocker-no-chainload', 'detail': ''});
      }
    }
    // An external disk that holds data is erased only once that is confirmed.
    final target = ScanResult.fromJson(_read(scanFile)).disk('${request['target_disk']}');
    if (!internal && target != null && target.hasData && request['scenario'] == 'isolated' &&
        request['confirmed_erase_of'] != target.path) {
      blockers.add({'code': 'erase-not-confirmed', 'detail': ''});
    }
    return Verdict.fromJson({'allowed': blockers.isEmpty, 'blockers': blockers, 'warnings': warnings});
  }

  @override
  Future<List<String>> checkSettings(Json settings, String password, {String? passphrase}) async {
    final problems = <String>[];
    if (taken.contains(settings['username'])) problems.add('username-taken');
    if (password.isEmpty) problems.add('password-empty');
    if (passphrase != null && passphrase.runes.length < 8) problems.add('passphrase-short');
    return problems;
  }

  @override
  Future<void> setLiveTimezone(String zone) async => liveTimezones.add(zone);

  @override
  Future<void> setLiveKeyboard(List<(String, String)> sources) async {
    liveKeyboard
      ..clear()
      ..addAll(sources);
  }

  @override
  Future<void> install(Json request, Json settings, String password, {String? passphrase}) async {
    installedRequest = request;
    installedSettings = settings;
    installedPassword = password;
    installedPassphrase = passphrase;
    unawaited(_play(request['extras'] is List && (request['extras'] as List).isNotEmpty,
        isolated: const {'isolated', 'isolated-alongside'}.contains(request['scenario'])));
  }

  Future<void> _play(bool extras, {bool isolated = false}) async {
    final steps = ['prepare', 'copy', 'mount', 'configure', if (extras) 'extras', 'bootloader', 'verify', 'finish'];
    var fraction = 0.0;
    for (final step in steps) {
      if (step == failAt) {
        _events.add(FinishedEvent.fromJson({
          'ok': false,
          'step': step,
          'message': 'grub-install failed (1): /boot/efi is not an EFI partition',
          'log': '/run/oboro-installer/install.log',
        }));
        return;
      }
      for (final f in [0.0, 0.5, 1.0]) {
        fraction = (fraction + 0.04).clamp(0, 0.99);
        _events.add(ProgressEvent.fromJson(
            {'step': step, 'step_fraction': f, 'fraction': fraction, 'steps': steps, 'elapsed': fraction * 600}));
        if (!instant) await Future<void>.delayed(const Duration(milliseconds: 400));
      }
    }
    _events.add(ProgressEvent.fromJson({'step': 'finish', 'step_fraction': 1.0, 'fraction': 1.0, 'steps': steps}));
    _events.add(FinishedEvent.fromJson({
      'ok': true,
      'secure_boot': {
        'enabled': secureBoot,
        // As the engine: with Secure Boot on, this computer is asked for the
        // key, an external disk's too; without, an external disk has it on
        // its ESP for whichever computer it meets.
        'enrolment': secureBoot ? 'queued' : (isolated ? 'from-disk' : 'none'),
        if (secureBoot) 'code': enrolCode,
        'key_file': isolated ? 'ENROLL_THIS_KEY_IN_MOKMANAGER.cer' : 'EFI/oboro/ENROLL_THIS_KEY_IN_MOKMANAGER.cer',
        'volume': isolated ? 'OBORO_EXT' : 'OBORO_EFI',
      },
    }));
  }

  @override
  Stream<InstallEvent> get events => _events.stream;

  @override
  Future<List<String>> log() async => [
        '21:04:11 installation started',
        '21:04:12 \$ sfdisk --dump /dev/nvme0n1',
        '21:09:40 \$ chroot /mnt/oboro-target grub-install --target=x86_64-efi',
        '21:09:41 grub-install: error: /boot/efi is not an EFI partition.',
      ];

  @override
  Future<void> powerOff() async => poweredOff = true;

  @override
  Future<void> close() async => closed = true;
}
