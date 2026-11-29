import 'package:flutter/services.dart';

/// The installer's window as GTK sees it (linux/runner/my_application.cc):
/// whether it may be closed, and closing it.
class WindowControl {
  WindowControl({MethodChannel? channel}) : _channel = channel ?? const MethodChannel('org.oboro.Installer/window') {
    _channel.setMethodCallHandler((call) async {
      if (call.method == 'closeRefused') onCloseRefused?.call();
      return null;
    });
  }

  final MethodChannel _channel;

  /// Called when the user tried to close the window while it may not close.
  void Function()? onCloseRefused;

  Future<void> setClosable(bool closable) async {
    try {
      await _channel.invokeMethod<void>('setClosable', closable);
    } on MissingPluginException {
      // Tests, or a runner without the channel.
    }
  }

  Future<void> setTitle(String title) async {
    try {
      await _channel.invokeMethod<void>('setTitle', title);
    } on MissingPluginException {
      // Tests.
    }
  }

  Future<void> close() async {
    try {
      await _channel.invokeMethod<void>('close');
    } on MissingPluginException {
      await SystemNavigator.pop();
    }
  }
}
