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
  Future<List<String>> checkSettings(Json settings, String password);

  /// The live session's clock follows the zone that was picked.
  Future<void> setLiveTimezone(String zone);

  /// The live session types with the layouts that were picked, so that the
  /// password is entered with the keys the installed system will use.
  /// Each source is ("xkb", "de+nodeadkeys").
  Future<void> setLiveKeyboard(List<(String, String)> sources);

  /// Starts the installation; progress arrives on [events].
  Future<void> install(Json request, Json settings, String password);
  Stream<InstallEvent> get events;

  Future<List<String>> log();
  Future<void> reboot();
  Future<void> close();
}
