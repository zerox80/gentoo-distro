import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../../state/account.dart';
import '../../state/installer_state.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// Encryption of the installed system, on a page of its own: no encryption,
/// a password at every start, or this computer's TPM. The password is typed
/// here with the layout the system gets, which is the one it is asked for with
/// at every start.
class EncryptionPage extends StatefulWidget {
  const EncryptionPage({super.key});

  @override
  State<EncryptionPage> createState() => _EncryptionPageState();
}

class _EncryptionPageState extends State<EncryptionPage> {
  late final TextEditingController _password;
  late final TextEditingController _repeat;
  final _passwordFocus = FocusNode();
  final _repeatFocus = FocusNode();
  final Set<String> _touched = {};
  bool _show = false;
  bool _initialised = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_initialised) return;
    _initialised = true;
    final state = InstallerScope.of(context);
    _password = TextEditingController(text: state.passphrase);
    _repeat = TextEditingController(text: state.passphraseRepeat);
    for (final (node, name) in [(_passwordFocus, 'password'), (_repeatFocus, 'repeat')]) {
      node.addListener(() {
        if (!node.hasFocus) setState(() => _touched.add(name));
      });
    }
  }

  @override
  void dispose() {
    _password.dispose();
    _repeat.dispose();
    _passwordFocus.dispose();
    _repeatFocus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = InstallerScope.of(context);
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final theme = Theme.of(context);
    final possible = state.selectedChoice?.canEncrypt == true;
    final tried = state.triedLeaving(WizardStep.encryption);
    String? shown(String field, String? code) =>
        _touched.contains(field) || tried ? l.passphraseError(code) : null;
    final strength = Account.strength(_password.text);
    final strengthColor = [palette.danger, palette.warning, palette.success, palette.success][strength];

    return ListView(key: const ValueKey('encryption'), padding: EdgeInsets.zero, children: [
          PageHeader(title: l.stepEncryption, subtitle: l.encryptionSubtitle),
          // Three ways, like the ways of installing: none, the password at
          // every start, or the TPM (only where it protects).
          for (final (mode, icon, title, body) in [
            ('none', Icons.lock_open_rounded, l.encryptionNoneTitle, l.encryptionNoneBody),
            ('password', Icons.password_rounded, l.encryptionPasswordTitle, l.encryptBody),
            if (state.tpmAvailable)
              ('tpm', Icons.memory_rounded, l.tpmUnlockTitle, [
                l.tpmUnlockBody,
                // An external disk meets other computers: one at a time opens it.
                if (state.selectedChoice?.isolated == true) l.tpmUnlockExternal,
                l.tpmUnlockAutologin,
              ].join(' ')),
          ]) ...[
            ChoiceCard(
              key: ValueKey('encryption-$mode'),
              selected: (possible ? state.encryptionMode : 'none') == mode,
              enabled: mode == 'none' || possible,
              onTap: () => state.setEncryptionMode(mode),
              icon: icon,
              title: title,
              subtitle: body,
            ),
            const SizedBox(height: 8),
          ],
          if (!possible) InfoBanner(text: l.encryptNoRoom, icon: Icons.info_outline_rounded),
          if (state.encrypting) ...[
            const SizedBox(height: 8),
            TextField(
              key: const ValueKey('passphrase'),
              controller: _password,
              focusNode: _passwordFocus,
              obscureText: !_show,
              enableSuggestions: false,
              autocorrect: false,
              textInputAction: TextInputAction.next,
              inputFormatters: [LengthLimitingTextInputFormatter(512)],
              decoration: InputDecoration(
                labelText: l.encryptPassword,
                prefixIcon: const Icon(Icons.key_rounded),
                errorText: shown('password', state.passphraseProblem),
                errorMaxLines: 3,
                suffixIcon: IconButton(
                  tooltip: _show ? l.passwordHide : l.passwordShow,
                  icon: Icon(_show ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                  onPressed: () => setState(() => _show = !_show),
                ),
              ),
              onChanged: (v) => state.updatePassphrase(value: v),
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
                      semanticsLabel: l.strengthName(strength),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Text(l.strengthName(strength), style: theme.textTheme.labelMedium?.copyWith(color: strengthColor)),
              ]),
            ],
            const SizedBox(height: 16),
            TextField(
              key: const ValueKey('passphrase-repeat'),
              controller: _repeat,
              focusNode: _repeatFocus,
              obscureText: !_show,
              enableSuggestions: false,
              autocorrect: false,
              textInputAction: TextInputAction.done,
              decoration: InputDecoration(
                labelText: l.encryptRepeat,
                prefixIcon: const Icon(Icons.lock_reset_rounded),
                errorText: shown('repeat', state.passphrase.isNotEmpty && !state.passphraseMatches
                    ? 'passphrase-mismatch'
                    : null),
              ),
              onChanged: (v) => state.updatePassphrase(repeat: v),
              onSubmitted: (_) => state.next(),
            ),
            const SizedBox(height: 10),
            Row(children: [
              Icon(Icons.keyboard_outlined, size: 16, color: palette.muted),
              const SizedBox(width: 6),
              Expanded(
                child: Text(l.typingWith(state.keyboardName),
                    style: theme.textTheme.bodySmall?.copyWith(color: palette.muted)),
              ),
            ]),
            const SizedBox(height: 12),
            InfoBanner(text: l.encryptWarning, kind: BannerKind.warning, icon: Icons.edit_note_rounded),
          ],
        ]);
  }
}
