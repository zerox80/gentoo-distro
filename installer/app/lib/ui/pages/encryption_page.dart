import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../l10n/generated/app_localizations.dart';
import '../../state/account.dart';
import '../../state/installer_state.dart';
import '../scope.dart';
import '../texts.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/qr_code.dart';

/// A scanner for the QR code that can be named: open source, on F-Droid and
/// in Google's store, and without the right to use the internet. For an
/// iPhone no such application is established; its own Camera reads the code.
const androidScanner = 'Binary Eye';

/// Encryption of the installed system, on a page of its own: no encryption,
/// a password at every start, or this computer's TPM. The password is typed
/// here with the layout the system gets, which is the one it is asked for with
/// at every start. Whoever has none in mind can have one made: five words
/// with capitals, hyphens and a digit, shown with their QR code.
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
  final _made = GlobalKey();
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

  /// Have the helper make a password: it replaces what is in both fields,
  /// and is shown in the clear, since it has to be read to be kept.
  Future<void> _generate() async {
    final state = InstallerScope.of(context);
    await state.generatePassphrase();
    if (!mounted || state.generated == null) return;
    _password.text = state.passphrase;
    _repeat.text = state.passphraseRepeat;
    setState(() => _show = true);
    // The words and their code appear below the fields: into view with them.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final panel = _made.currentContext;
      if (panel != null && mounted) Scrollable.ensureVisible(panel, alignment: 1);
    });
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
            if (state.canGeneratePassphrase) ...[
              const SizedBox(height: 10),
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: OutlinedButton.icon(
                  key: const ValueKey('generate-passphrase'),
                  onPressed: state.generating ? null : _generate,
                  icon: const Icon(Icons.casino_outlined, size: 18),
                  label: Text(state.generated == null ? l.passphraseGenerate : l.passphraseGenerateAgain),
                ),
              ),
              if (state.generateFailed) ...[
                const SizedBox(height: 10),
                InfoBanner(text: l.passphraseGenerateFailed, kind: BannerKind.warning),
              ],
              if (state.generated != null) ...[
                const SizedBox(height: 10),
                _GeneratedPassphrase(key: _made, words: state.generated!.passphrase, code: state.generated!.qr),
              ],
            ],
            const SizedBox(height: 12),
            InfoBanner(text: l.encryptWarning, kind: BannerKind.warning, icon: Icons.edit_note_rounded),
          ],
        ]);
  }
}

/// A password that was made, as text to show: its words in the given style,
/// and whatever is no letter (the digit, the hyphens) in the colour [mark].
TextSpan markedPassword(String password, TextStyle? style, Color mark) {
  final letters = RegExp(r'[A-Za-z]+');
  final spans = <TextSpan>[];
  var at = 0;
  for (final run in letters.allMatches(password)) {
    if (run.start > at) {
      spans.add(TextSpan(text: password.substring(at, run.start), style: TextStyle(color: mark)));
    }
    spans.add(TextSpan(text: run.group(0)));
    at = run.end;
  }
  if (at < password.length) {
    spans.add(TextSpan(text: password.substring(at), style: TextStyle(color: mark)));
  }
  return TextSpan(style: style, children: spans);
}

/// The five words that were made, to read and write down, and their QR code
/// to carry them to a phone.
class _GeneratedPassphrase extends StatelessWidget {
  const _GeneratedPassphrase({super.key, required this.words, required this.code});

  final String words;
  final List<String> code;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final palette = Palette.of(context);
    final theme = Theme.of(context);
    final small = theme.textTheme.bodySmall?.copyWith(color: palette.muted);
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: theme.colorScheme.primary.withValues(alpha: 0.06),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: theme.colorScheme.primary.withValues(alpha: 0.3)),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        QrCode(rows: code, label: l.passphraseQrLabel),
        const SizedBox(width: 16),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(l.passphraseGeneratedTitle, style: theme.textTheme.labelLarge),
            const SizedBox(height: 6),
            // The words are English and typed from left to right, whatever
            // the window's language is. In the font that tells 0 from O and
            // l from I, with the digit and the hyphens in another colour:
            // they are what is overlooked when a password is written down.
            Directionality(
              textDirection: TextDirection.ltr,
              child: SelectableText.rich(
                markedPassword(
                  words,
                  theme.textTheme.titleMedium?.copyWith(fontFamily: 'Adwaita Mono', fontWeight: FontWeight.w600),
                  theme.colorScheme.primary,
                ),
                key: const ValueKey('generated-words'),
              ),
            ),
            const SizedBox(height: 6),
            Text(l.passphraseGeneratedBody, style: theme.textTheme.bodySmall),
            const SizedBox(height: 8),
            Text(l.passphraseQrBody, style: small),
            const SizedBox(height: 4),
            Text(l.passphraseQrApps(androidScanner), style: small),
          ]),
        ),
      ]),
    );
  }
}
