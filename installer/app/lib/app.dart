import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'l10n/generated/app_localizations.dart';
import 'platform/window.dart';
import 'state/installer_state.dart';
import 'ui/pages/end_pages.dart';
import 'ui/scope.dart';
import 'ui/shell.dart';
import 'ui/theme.dart';

class InstallerApp extends StatefulWidget {
  const InstallerApp({super.key, required this.state, required this.window, this.animate = true});

  final InstallerState state;
  final WindowControl window;
  final bool animate;

  @override
  State<InstallerApp> createState() => _InstallerAppState();
}

class _InstallerAppState extends State<InstallerApp> {
  final _messenger = GlobalKey<ScaffoldMessengerState>();
  bool? _closable;
  String? _title;

  @override
  void initState() {
    super.initState();
    HardwareKeyboard.instance.addHandler(_onKey);
    widget.state.addListener(_follow);
    widget.window.onCloseRefused = () {
      final context = _messenger.currentContext;
      if (context == null) return;
      _messenger.currentState?.showSnackBar(SnackBar(content: Text(AppLocalizations.of(context).cannotClose)));
    };
    _follow();
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_onKey);
    widget.state.removeListener(_follow);
    super.dispose();
  }

  /// Ctrl+Enter or Alt+Right for Next, Alt+Left for Back, wherever the focus
  /// is, and also when nothing has it: after a click in a list nothing may
  /// hold the focus, and a Shortcuts widget then hears no key at all.
  bool _onKey(KeyEvent event) {
    if (event is! KeyDownEvent) return false;
    final keyboard = HardwareKeyboard.instance;
    final key = event.logicalKey;
    final enter = key == LogicalKeyboardKey.enter || key == LogicalKeyboardKey.numpadEnter;
    if ((keyboard.isControlPressed && enter) || (keyboard.isAltPressed && key == LogicalKeyboardKey.arrowRight)) {
      return widget.state.next();
    }
    if (keyboard.isAltPressed && key == LogicalKeyboardKey.arrowLeft) {
      return widget.state.back();
    }
    return false;
  }

  void _follow() {
    final closable = widget.state.closable;
    if (closable != _closable) {
      _closable = closable;
      widget.window.setClosable(closable);
    }
  }

  Future<void> _close() async {
    await widget.state.backend.close();
    await widget.window.close();
  }

  @override
  Widget build(BuildContext context) {
    return InstallerScope(
      state: widget.state,
      window: widget.window,
      child: ListenableBuilder(
        listenable: widget.state,
        builder: (context, _) => MaterialApp(
          debugShowCheckedModeBanner: false,
          onGenerateTitle: (context) {
            final title = AppLocalizations.of(context).appTitle(widget.state.distroName);
            if (title != _title) {
              _title = title;
              widget.window.setTitle(title);
            }
            return title;
          },
          scaffoldMessengerKey: _messenger,
          theme: buildTheme(Brightness.light),
          darkTheme: buildTheme(Brightness.dark),
          themeMode: ThemeMode.system,
          locale: widget.state.uiLocale,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: [AppLocalizations.delegate, ...GlobalMaterialLocalizations.delegates],
          home: Builder(builder: (context) {
            final status = statusPageFor(widget.state.phase, onClose: _close, onRetry: widget.state.start);
            return Scaffold(
              body: AnimatedSwitcher(
                duration: Duration(milliseconds: widget.animate ? 300 : 0),
                child: status != null
                    ? KeyedSubtree(key: ValueKey(widget.state.phase), child: status)
                    : Shell(key: const ValueKey('shell'), animate: widget.animate, onClose: _close),
              ),
            );
          }),
        ),
      ),
    );
  }
}
