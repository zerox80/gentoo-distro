import 'dart:async';

import 'model.dart';

/// The helper answered with an error. [code] is one of the helper's codes
/// ("already-running", "settings-invalid", ...), [message] is for the log.
class BackendError implements Exception {
  BackendError(this.code, [this.message = '']);

  final String code;
  final String message;

  @override
  String toString() => 'BackendError($code: $message)';
}

/// Everything the window needs from the system. [HelperBackend] talks to the
/// privileged helper; [FakeBackend] plays a made-up machine for the tests.
abstract class Backend {
  Future<Hello> hello();
  Future<Catalog> catalog(String uiLocale);
  Future<ScanResult> scan();
  Future<Verdict> check(Json request);
  /// With [passphrase], the installation is encrypted and its password is
  /// judged too.
  Future<List<String>> checkSettings(Json settings, String password, {String? passphrase});

  /// A password for the disk, for whoever has none in mind: five words
  /// picked at random by the helper, and their QR code. Only where
  /// [Hello.passphraseGenerator] says so.
  Future<GeneratedPassphrase> generatePassphrase();

  /// The live session's clock follows the zone that was picked.
  Future<void> setLiveTimezone(String zone);

  /// The live session types with the layouts that were picked, so that the
  /// password is entered with the keys the installed system will use.
  /// Each source is ("xkb", "de+nodeadkeys").
  Future<void> setLiveKeyboard(List<(String, String)> sources);

  /// Starts the installation; progress arrives on [events]. [passphrase] is
  /// the disk's password of an encrypted installation.
  Future<void> install(Json request, Json settings, String password, {String? passphrase});
  Stream<InstallEvent> get events;

  Future<List<String>> log();
  /// Switch the computer off, at the end; the installation medium comes out then.
  Future<void> powerOff();
  Future<void> close();
}
