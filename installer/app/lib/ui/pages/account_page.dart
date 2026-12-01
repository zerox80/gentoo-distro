import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../../state/account.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';

class AccountPage extends StatefulWidget {
  const AccountPage({super.key});

  @override
  State<AccountPage> createState() => _AccountPageState();
}

class _AccountPageState extends State<AccountPage> {
  late final TextEditingController _fullname;
  late final TextEditingController _username;
  late final TextEditingController _hostname;
  late final TextEditingController _password;
  late final TextEditingController _repeat;
  final _usernameFocus = FocusNode();
  final _hostnameFocus = FocusNode();
  final _passwordFocus = FocusNode();
  final _repeatFocus = FocusNode();
  bool _show = false;
  bool _capsLock = false;
  // Errors appear for a field once it was left, or once Next was tried.
  final Set<String> _touched = {};
  bool _initialised = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_initialised) return;
    _initialised = true;
    final account = InstallerScope.of(context).account;
    _fullname = TextEditingController(text: account.fullname);
    _username = TextEditingController(text: account.username);
    _hostname = TextEditingController(text: account.hostname);
    _password = TextEditingController(text: account.password);
    _repeat = TextEditingController(text: account.repeat);
    for (final (node, name) in [
      (_usernameFocus, 'username'),
      (_hostnameFocus, 'hostname'),
      (_passwordFocus, 'password'),
      (_repeatFocus, 'repeat'),
    ]) {
      node.addListener(() {
        if (!node.hasFocus) setState(() => _touched.add(name));
      });
    }
    HardwareKeyboard.instance.addHandler(_onKey);
    _capsLock = HardwareKeyboard.instance.lockModesEnabled.contains(KeyboardLockMode.capsLock);
  }

  bool _onKey(KeyEvent event) {
    final caps = HardwareKeyboard.instance.lockModesEnabled.contains(KeyboardLockMode.capsLock);
    if (caps != _capsLock && mounted) setState(() => _capsLock = caps);
    return false;
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_onKey);
    for (final c in [_fullname, _username, _hostname, _password, _repeat]) {
      c.dispose();
    }
    for (final f in [_usernameFocus, _hostnameFocus, _passwordFocus, _repeatFocus]) {
      f.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final account = state.account;
    final taken = state.hello?.takenNames ?? const <String>{};
    String? shown(String field, String? code) =>
        _touched.contains(field) || state.triedLeaving(state.step) ? l.accountError(code) : null;

    // The user name follows the full name until it is typed by hand.
    if (!account.usernameEdited && _username.text != account.username) {
      _username.value = TextEditingValue(
        text: account.username,
        selection: TextSelection.collapsed(offset: account.username.length),
      );
    }
    final strength = Account.strength(_password.text);
    final strengthColor = [palette.danger, palette.warning, palette.success, palette.success][strength];

    return ListView(padding: EdgeInsets.zero, children: [
      PageHeader(title: l.accountTitle, subtitle: l.accountSubtitle),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            TextField(
              controller: _fullname,
              autofocus: true,
              textInputAction: TextInputAction.next,
              decoration: InputDecoration(
                labelText: l.fullNameLabel,
                prefixIcon: const Icon(Icons.person_outline_rounded),
                errorText: l.accountError(account.fullnameProblem()),
              ),
              onChanged: (v) => state.updateAccount((a) => a.setFullname(v)),
              onSubmitted: (_) => _usernameFocus.requestFocus(),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _username,
              focusNode: _usernameFocus,
              textInputAction: TextInputAction.next,
              inputFormatters: [FilteringTextInputFormatter.allow(RegExp('[a-z0-9_-]')), LengthLimitingTextInputFormatter(32)],
              decoration: InputDecoration(
                labelText: l.usernameLabel,
                helperText: l.usernameHelp,
                prefixIcon: const Icon(Icons.alternate_email_rounded),
                errorText: shown('username', account.usernameProblem(taken)),
                errorMaxLines: 3,
              ),
              onChanged: (v) => state.updateAccount((a) => a.setUsername(v)),
              onSubmitted: (_) => _passwordFocus.requestFocus(),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _password,
              focusNode: _passwordFocus,
              obscureText: !_show,
              enableSuggestions: false,
              autocorrect: false,
              textInputAction: TextInputAction.next,
              decoration: InputDecoration(
                labelText: l.passwordLabel,
                prefixIcon: const Icon(Icons.lock_outline_rounded),
                errorText: shown(
                    'password',
                    account.password.isEmpty
                        ? 'password-empty'
                        : account.password.runes.length < state.minAccountPassword
                            ? 'password-short'
                            : null),
                suffixIcon: IconButton(
                  tooltip: _show ? l.passwordHide : l.passwordShow,
                  icon: Icon(_show ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                  onPressed: () => setState(() => _show = !_show),
                ),
              ),
              onChanged: (v) => state.updateAccount((a) => a.password = v),
              onSubmitted: (_) => _repeatFocus.requestFocus(),
            ),
            if (_password.text.isNotEmpty) ...[
              const SizedBox(height: 8),
              Row(children: [
                Expanded(
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(4),
                    child: LinearProgressIndicator(
                      value: (strength + 1) / 4,
                      minHeight: 6,
                      color: strengthColor,
                      backgroundColor: palette.free,
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Text(l.strengthName(strength),
                    style: Theme.of(context).textTheme.labelMedium?.copyWith(color: strengthColor)),
              ]),
              if (strength <= 1) ...[
                const SizedBox(height: 4),
                Text(l.passwordWeakHint, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: palette.muted)),
              ],
            ],
            const SizedBox(height: 16),
            TextField(
              controller: _repeat,
              focusNode: _repeatFocus,
              obscureText: !_show,
              enableSuggestions: false,
              autocorrect: false,
              textInputAction: TextInputAction.next,
              decoration: InputDecoration(
                labelText: l.passwordRepeatLabel,
                prefixIcon: const Icon(Icons.lock_reset_rounded),
                errorText: shown('repeat', account.password.isNotEmpty && account.password != account.repeat
                    ? 'password-mismatch'
                    : null),
              ),
              onChanged: (v) => state.updateAccount((a) => a.repeat = v),
              onSubmitted: (_) => _hostnameFocus.requestFocus(),
            ),
            const SizedBox(height: 10),
            Wrap(spacing: 16, runSpacing: 4, children: [
              Row(mainAxisSize: MainAxisSize.min, children: [
                Icon(Icons.keyboard_outlined, size: 16, color: palette.muted),
                const SizedBox(width: 6),
                Text(l.typingWith(state.keyboardName),
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(color: palette.muted)),
              ]),
              if (_capsLock)
                Row(mainAxisSize: MainAxisSize.min, children: [
                  Icon(Icons.keyboard_capslock_rounded, size: 16, color: palette.warning),
                  const SizedBox(width: 6),
                  Text(l.capsLockOn, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: palette.warning)),
                ]),
            ]),
          ]),
        ),
      ),
      const SizedBox(height: 14),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            TextField(
              controller: _hostname,
              focusNode: _hostnameFocus,
              inputFormatters: [FilteringTextInputFormatter.allow(RegExp('[a-z0-9-]')), LengthLimitingTextInputFormatter(63)],
              decoration: InputDecoration(
                labelText: l.hostnameLabel,
                helperText: l.hostnameHelp,
                prefixIcon: const Icon(Icons.computer_rounded),
                errorText: shown('hostname', account.hostnameProblem()),
                errorMaxLines: 3,
              ),
              onChanged: (v) => state.updateAccount((a) => a.setHostname(v)),
              onSubmitted: (_) => state.next(),
            ),
            const SizedBox(height: 8),
            SwitchListTile(
              key: const ValueKey('autologin'),
              contentPadding: EdgeInsets.zero,
              value: account.autologin && !state.autologinBlocked,
              onChanged: state.autologinBlocked ? null : (v) => state.updateAccount((a) => a.autologin = v),
              title: Text(l.autologinLabel),
              subtitle: Text(state.autologinBlocked ? l.autologinTpmOff : l.autologinHelp),
            ),
          ]),
        ),
      ),
    ]);
  }
}
