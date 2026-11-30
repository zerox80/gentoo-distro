import 'dart:io';

import 'package:material_ui/material_ui.dart';

import 'app.dart';
import 'backend/backend.dart';
import 'backend/fake_backend.dart';
import 'backend/helper_backend.dart';
import 'platform/window.dart';
import 'state/installer_state.dart';

/// The installer of Oboro OS.
///
///     oboro_installer                  the real thing, through the helper
///     oboro_installer --demo <dir>     a made-up machine from fixtures, for
///                                      trying the window without root
Future<void> main(List<String> args) async {
  WidgetsFlutterBinding.ensureInitialized();
  final demo = args.indexOf('--demo');
  final Backend backend;
  if (demo >= 0 && demo + 1 < args.length) {
    backend = FakeBackend(fixtures: Directory(args[demo + 1]), instant: false);
  } else {
    backend = await HelperBackend.start();
  }
  // Starts in the live session's language (en_US unless the boot menu said
  // otherwise); the first page changes it.
  final lang = Platform.environment['LANG'] ?? '';
  final state = InstallerState(backend, initialLocale: lang.contains('_') ? lang : 'en_US.UTF-8');
  runApp(InstallerApp(state: state, window: WindowControl()));
  await state.start();
}
