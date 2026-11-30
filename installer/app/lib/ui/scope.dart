import 'package:flutter/widgets.dart';

import '../platform/window.dart';
import '../state/installer_state.dart';

/// Hands the installer's state to every page, and rebuilds them when it changes.
class InstallerScope extends InheritedNotifier<InstallerState> {
  const InstallerScope({super.key, required InstallerState state, required this.window, required super.child})
      : super(notifier: state);

  final WindowControl window;

  static InstallerState of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<InstallerScope>()!.notifier!;

  static WindowControl windowOf(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<InstallerScope>()!.window;
}
