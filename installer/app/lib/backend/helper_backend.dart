import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';

import 'backend.dart';
import 'model.dart';

/// Talks to /usr/libexec/oboro-installer/helper, which runs as root, through
/// its standard input and output: one JSON object per line.
class HelperBackend implements Backend {
  HelperBackend._(this._process) {
    _process.stdout.transform(utf8.decoder).transform(const LineSplitter()).listen(
          _onLine,
          onDone: _onGone,
        );
    // The helper's own complaints go to this program's standard error, which
    // the launcher keeps in the session log.
    _process.stderr.listen(stderr.add);
    _process.exitCode.then((_) => _onGone());
  }

  static const helperPath = '/usr/libexec/oboro-installer/helper';

  /// Starts the helper through sudo, which the live session's user may use
  /// without a password. [command] replaces that, for trying the window
  /// against a helper started some other way.
  static Future<HelperBackend> start({List<String>? command}) async {
    final argv = command ?? ['sudo', '--non-interactive', helperPath];
    final process = await Process.start(argv.first, argv.sublist(1));
    return HelperBackend._(process);
  }

  final Process _process;
  final _pending = <int, Completer<Object?>>{};
  final _events = StreamController<InstallEvent>.broadcast();
  int _nextId = 1;
  bool _gone = false;

  void _onLine(String line) {
    Object? message;
    try {
      message = jsonDecode(line);
    } on FormatException {
      return;
    }
    if (message is! Map) return;
    final json = message.cast<String, Object?>();
    final event = json['event'];
    if (event == 'progress') {
      _events.add(ProgressEvent.fromJson(json));
      return;
    }
    if (event == 'finished') {
      _events.add(FinishedEvent.fromJson(json));
      return;
    }
    final id = json['id'];
    if (id is! int) return;
    final completer = _pending.remove(id);
    if (completer == null) return;
    final error = json['error'];
    if (error is Map) {
      completer.completeError(BackendError('${error['code'] ?? 'error'}', '${error['message'] ?? ''}'));
    } else {
      completer.complete(json['result']);
    }
  }

  void _onGone() {
    if (_gone) return;
    _gone = true;
    for (final completer in _pending.values) {
      completer.completeError(BackendError('helper-gone'));
    }
    _pending.clear();
    _events.add(FinishedEvent.failure('helper', 'helper-gone'));
  }

  /// Requests are written one after the other: two writes, or two flushes,
  /// on a process's input at the same time are an error ("StreamSink is
  /// bound to a stream"), and the window asks for several things at once.
  Future<void> _writing = Future.value();

  Future<Json> _call(String method, [Json params = const {}]) async {
    if (_gone) throw BackendError('helper-gone');
    final id = _nextId++;
    final completer = Completer<Object?>();
    _pending[id] = completer;
    final line = jsonEncode({'id': id, 'method': method, 'params': params});
    final written = _writing.then((_) async {
      _process.stdin.writeln(line);
      await _process.stdin.flush();
    });
    // A failed write must not stop the ones after it; it fails this call.
    _writing = written.catchError((Object _) {});
    try {
      await written;
    } catch (error) {
      _pending.remove(id);
      throw BackendError('helper-gone', '$error');
    }
    final result = await completer.future;
    return result is Map ? result.cast<String, Object?>() : const {};
  }

  /// Any method by name, for the tests.
  @visibleForTesting
  Future<Json> callForTest(String method) => _call(method);

  @override
  Future<Hello> hello() async => Hello.fromJson(await _call('hello'));

  @override
  Future<Catalog> catalog(String uiLocale) async => Catalog.fromJson(await _call('catalog', {'locale': uiLocale}));

  @override
  Future<ScanResult> scan() async => ScanResult.fromJson(await _call('scan'));

  @override
  Future<Verdict> check(Json request) async => Verdict.fromJson(await _call('check', {'request': request}));

  @override
  Future<List<String>> checkSettings(Json settings, String password, {String? passphrase}) async {
    final result = await _call('check-settings', {
      'settings': settings,
      'password': password,
      if (passphrase != null) ...{'encrypt': true, 'passphrase': passphrase},
    });
    final problems = result['problems'];
    return problems is List ? problems.map((p) => '$p').toList() : const [];
  }

  @override
  Future<GeneratedPassphrase> generatePassphrase() async =>
      GeneratedPassphrase.fromJson(await _call('generate-passphrase'));

  @override
  Future<void> setLiveTimezone(String zone) => _call('set-live-timezone', {'timezone': zone});

  @override
  Future<void> setLiveKeyboard(List<(String, String)> sources) async {
    final value = '[${sources.map((s) => "('${s.$1}', '${s.$2}')").join(', ')}]';
    // The window runs as the live session's user, so its own gsettings
    // reaches the session's keyboard directly.
    await Process.run('gsettings', ['set', 'org.gnome.desktop.input-sources', 'sources', value]);
  }

  @override
  Future<void> install(Json request, Json settings, String password, {String? passphrase}) =>
      _call('install', {
        'request': request,
        'settings': settings,
        'password': password,
        'passphrase': ?passphrase,
      });

  @override
  Stream<InstallEvent> get events => _events.stream;

  @override
  Future<List<String>> log() async {
    final result = await _call('log');
    final lines = result['lines'];
    return lines is List ? lines.map((l) => '$l').toList() : const [];
  }

  @override
  Future<void> powerOff() => _call('poweroff');

  @override
  Future<void> close() async {
    if (_gone) return;
    try {
      await _call('quit').timeout(const Duration(seconds: 2));
    } catch (_) {
      // Gone already, or busy: closing its input ends it either way.
    }
    await _process.stdin.close();
  }
}
