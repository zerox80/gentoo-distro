import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/widgets.dart';

import '../backend/backend.dart';
import '../backend/model.dart';
import 'account.dart';

enum Phase { starting, alreadyRunning, helperFailed, wizard, installing, finished, failed }

enum WizardStep { language, keyboard, timezone, disk, encryption, software, account, summary }

/// The languages the installer's own window is translated into. Every other
/// language can still be installed; the window is then shown in English.
const uiLocales = <Locale>[
  Locale('en'), Locale('de'), Locale('fr'), Locale('es'), Locale('it'), Locale('pt'),
  Locale('pt', 'BR'), Locale('nl'), Locale('pl'), Locale('tr'), Locale('ru'), Locale('uk'),
  Locale('ja'), Locale('zh'), Locale('zh', 'TW'), Locale('ko'), Locale('ar'),
];

/// The window's language for a system locale: "pt_BR.UTF-8" is Brazilian
/// Portuguese, "zh_HK.UTF-8" traditional Chinese, "is_IS.UTF-8" English.
Locale uiLocaleFor(String systemLocale) {
  final base = systemLocale.split(RegExp('[.@]')).first;
  final parts = base.split('_');
  final language = parts.first;
  final territory = parts.length > 1 ? parts[1] : '';
  if (language == 'pt') return territory == 'BR' ? const Locale('pt', 'BR') : const Locale('pt');
  if (language == 'zh') {
    return const {'TW', 'HK', 'MO'}.contains(territory) ? const Locale('zh', 'TW') : const Locale('zh');
  }
  for (final locale in uiLocales) {
    if (locale.languageCode == language && locale.countryCode == null) return locale;
  }
  return const Locale('en');
}

bool isTranslated(String systemLocale) {
  final language = systemLocale.split(RegExp('[_.@]')).first;
  return uiLocales.any((l) => l.languageCode == language);
}

/// The locale the helper translates names into for a window language.
String catalogLocaleFor(Locale ui) {
  if (ui.countryCode != null) return '${ui.languageCode}_${ui.countryCode}';
  if (ui.languageCode == 'zh') return 'zh_CN';
  return ui.languageCode;
}

/// Everything the user has chosen, the pages they are on, and the
/// installation once it runs. Pages only read from here and call its methods.
class InstallerState extends ChangeNotifier {
  InstallerState(this.backend, {this.initialLocale = 'en_US.UTF-8', DateTime Function()? clock})
      : locale = initialLocale,
        _clock = clock ?? DateTime.now {
    _shownAt = _clock().subtract(settle);
  }

  /// A click this soon after a page appeared is the second half of a double
  /// click on the button of the page before it, not a decision.
  static const settle = Duration(milliseconds: 400);

  final Backend backend;
  final String initialLocale;
  final DateTime Function() _clock;

  Phase phase = Phase.starting;
  Hello? hello;
  Catalog? catalog;
  ScanResult? scan;
  Object? startError;
  final Map<String, Catalog> _catalogs = {};

  // --- choices ---
  String locale;
  String layout = 'us';
  String variant = '';
  bool keyboardChosen = false;
  String timezone = 'UTC';
  bool timezoneChosen = false;
  String? diskPath;
  String? choiceKey;
  final Set<String> extras = {};
  final Account account = Account();
  final Set<String> ticked = {};
  Verdict verdict = const Verdict.pending();
  bool checking = false;

  /// The new system's share of a partition that is made smaller, per choice.
  final Map<String, int> _shares = {};

  /// How much of a whole disk or of free space the new system takes, per
  /// disk and choice ("free-space" is a choice of more than one disk).
  final Map<String, int> _sizes = {};

  // --- encryption ---
  bool encrypt = false;

  /// Opened by the TPM at start rather than with the password at every
  /// start (the disk page's third way, offered when it can be).
  bool tpmUnlock = false;
  String passphrase = '';
  String passphraseRepeat = '';

  /// The password the installer made for the disk, and its QR code, for as
  /// long as it is the one in the field: typed over, the code on the page
  /// would be that of other words.
  GeneratedPassphrase? generated;
  bool generating = false;
  bool generateFailed = false;

  /// The same rule as the helper's (system.MIN_PASSPHRASE).
  static const minPassphrase = 8;
  List<String> settingsProblems = const [];

  WizardStep step = WizardStep.language;
  late DateTime _shownAt;
  WizardStep? furthest;

  // --- installation ---
  ProgressEvent? progress;
  FinishedEvent? finished;
  DateTime? installStarted;
  List<String> logLines = const [];
  StreamSubscription<InstallEvent>? _events;

  Locale get uiLocale => uiLocaleFor(locale);
  String get distroName => hello?.distroName ?? 'Oboro OS';
  bool get closable => phase != Phase.installing;

  // --- start ---

  Future<void> start() async {
    phase = Phase.starting;
    startError = null;
    notifyListeners();
    try {
      hello = await backend.hello();
      if (hello!.alreadyRunning) {
        phase = Phase.alreadyRunning;
        notifyListeners();
        return;
      }
      final results = await Future.wait([_catalogFor(uiLocale), backend.scan()]);
      catalog = results[0] as Catalog;
      scan = results[1] as ScanResult;
    } catch (error) {
      startError = error;
      phase = Phase.helperFailed;
      notifyListeners();
      return;
    }
    if (catalog!.language(locale) == null) locale = 'en_US.UTF-8';
    _applyLocaleDefaults();
    for (final extra in scan!.extras) {
      if (extra.preselected) extras.add(extra.key);
    }
    final selectable = scan!.disks.where((d) => d.selectable).toList();
    if (selectable.length == 1) selectDisk(selectable.single.path, notify: false);
    phase = Phase.wizard;
    _shownAt = _clock();
    notifyListeners();
    unawaited(_applyLiveKeyboard());
  }

  Future<Catalog> _catalogFor(Locale ui) async {
    final key = catalogLocaleFor(ui);
    return _catalogs[key] ??= await backend.catalog(key);
  }

  Future<void> rescan() async {
    scan = await backend.scan();
    if (diskPath != null && scan!.disk(diskPath!)?.selectable != true) {
      diskPath = null;
      choiceKey = null;
    }
    notifyListeners();
  }

  // --- pages ---

  List<WizardStep> get steps => [
        WizardStep.language,
        WizardStep.keyboard,
        WizardStep.timezone,
        WizardStep.disk,
        // A page of its own: with the TPM, the password and its repetition it
        // does not fit below the disks and the ways of installing.
        WizardStep.encryption,
        if (scan != null && scan!.extras.isNotEmpty) WizardStep.software,
        WizardStep.account,
        WizardStep.summary,
      ];

  int get stepIndex => steps.indexOf(step);

  bool reached(WizardStep s) => furthest != null && steps.indexOf(s) <= steps.indexOf(furthest!);

  bool canLeave(WizardStep s) {
    switch (s) {
      case WizardStep.language:
        return catalog?.language(locale) != null;
      case WizardStep.keyboard:
        final k = catalog?.keyboard(layout);
        return k != null && (variant.isEmpty || k.variantNamed(variant) != null);
      case WizardStep.timezone:
        return catalog?.zone(timezone) != null;
      case WizardStep.disk:
        return selectedDisk?.selectable == true && selectedChoice != null;
      case WizardStep.encryption:
        return !encrypting || (passphraseProblem == null && passphraseMatches);
      case WizardStep.software:
        return true;
      case WizardStep.account:
        return account.problems(hello?.takenNames ?? const {}, minPassword: minAccountPassword).isEmpty;
      case WizardStep.summary:
        return canInstall;
    }
  }

  bool get settled => _clock().difference(_shownAt) >= settle;

  void _show(WizardStep s) {
    step = s;
    _shownAt = _clock();
    final index = steps.indexOf(s);
    if (furthest == null || index > steps.indexOf(furthest!)) furthest = s;
    if (s == WizardStep.summary) {
      // Nothing is ticked on a new visit, however often the user came here.
      ticked.clear();
      verdict = const Verdict.pending();
      unawaited(refreshVerdict());
      unawaited(refreshSettings());
    }
    notifyListeners();
  }

  final Set<WizardStep> _tried = {};

  /// Whether the user pressed Next on this page while it was not complete:
  /// from then on its fields show what is missing.
  bool triedLeaving(WizardStep s) => _tried.contains(s);

  /// The page's main button. Returns whether it did anything.
  bool next() {
    if (phase != Phase.wizard || !settled) return false;
    if (!canLeave(step)) {
      if (_tried.add(step)) notifyListeners();
      return false;
    }
    if (step == WizardStep.summary) {
      unawaited(startInstall());
      return true;
    }
    _show(steps[stepIndex + 1]);
    return true;
  }

  bool back() {
    if (phase != Phase.wizard || stepIndex == 0) return false;
    _show(steps[stepIndex - 1]);
    return true;
  }

  /// From the list of steps: only to a page that was reached before, and
  /// never past one that is not complete.
  bool goTo(WizardStep target) {
    if (phase != Phase.wizard || !steps.contains(target) || !reached(target)) return false;
    final to = steps.indexOf(target);
    for (var i = 0; i < to; i++) {
      if (!canLeave(steps[i])) return false;
    }
    _show(target);
    return true;
  }

  // --- language, keyboard, time zone ---

  Future<void> selectLocale(String value) async {
    if (catalog?.language(value) == null) return;
    locale = value;
    notifyListeners();
    try {
      catalog = await _catalogFor(uiLocale);
    } catch (_) {
      // Names stay in the language they were in.
    }
    _applyLocaleDefaults();
    notifyListeners();
    unawaited(_applyLiveKeyboard());
  }

  void _applyLocaleDefaults() {
    final defaults = catalog?.defaults[locale];
    if (defaults == null) return;
    if (!keyboardChosen && catalog!.keyboard(defaults.layout) != null) {
      layout = defaults.layout;
      variant = defaults.variant;
    }
    if (!timezoneChosen && catalog!.zone(defaults.timezone) != null) {
      if (timezone != defaults.timezone) {
        timezone = defaults.timezone;
        unawaited(backend.setLiveTimezone(timezone).catchError((_) {}));
      }
    }
  }

  void selectKeyboard(String newLayout, [String newVariant = '']) {
    final k = catalog?.keyboard(newLayout);
    if (k == null || (newVariant.isNotEmpty && k.variantNamed(newVariant) == null)) return;
    layout = newLayout;
    variant = newVariant;
    keyboardChosen = true;
    notifyListeners();
    unawaited(_applyLiveKeyboard());
  }

  bool get needsLatinCompanion {
    final k = catalog?.keyboard(layout);
    if (k == null || layout == 'us') return false;
    if (variant.isNotEmpty) return k.variantNamed(variant)?.latinCompanion ?? k.latinCompanion;
    return k.latinCompanion;
  }

  List<(String, String)> get keyboardSources => [
        ('xkb', variant.isEmpty ? layout : '$layout+$variant'),
        if (needsLatinCompanion) ('xkb', 'us'),
      ];

  /// The input method the helper sets up for the chosen language (it decides
  /// that itself, from the locale; this is only for showing it).
  String? get inputMethod => catalog?.defaults[locale]?.inputMethod;

  String get keyboardName {
    final k = catalog?.keyboard(layout);
    if (k == null) return layout;
    if (variant.isEmpty) return k.name;
    return k.variantNamed(variant)?.name ?? k.name;
  }

  Future<void> _applyLiveKeyboard() async {
    try {
      await backend.setLiveKeyboard(keyboardSources);
    } catch (_) {
      // The session keeps its layout; the installed system still gets the
      // one that was picked.
    }
  }

  void selectTimezone(String zone) {
    if (catalog?.zone(zone) == null) return;
    timezone = zone;
    timezoneChosen = true;
    notifyListeners();
    unawaited(backend.setLiveTimezone(zone).catchError((_) {}));
  }

  // --- disk ---

  DiskInfo? get selectedDisk => diskPath == null ? null : scan?.disk(diskPath!);
  ChoiceInfo? get selectedChoice => choiceKey == null ? null : selectedDisk?.choice(choiceKey!);

  void selectDisk(String path, {bool notify = true}) {
    final disk = scan?.disk(path);
    if (disk == null || !disk.selectable) return;
    if (diskPath != path) {
      diskPath = path;
      choiceKey = disk.choices.length == 1 ? disk.choices.single.key : null;
      ticked.clear();
    }
    if (notify) notifyListeners();
  }

  void selectChoice(String key) {
    if (selectedDisk?.choice(key) == null) return;
    choiceKey = key;
    ticked.clear();
    notifyListeners();
  }

  void setExtra(String key, bool on) {
    if (on) {
      extras.add(key);
    } else {
      extras.remove(key);
    }
    notifyListeners();
  }

  /// The picked extras in the order they are offered; only offered ones.
  List<String> get pickedExtras => [
        for (final e in scan?.extras ?? const <ExtraInfo>[])
          if (extras.contains(e.key)) e.key,
      ];

  // --- making room ---

  /// The smallest share for the new system: /boot needs room as well when
  /// the system is encrypted.
  int shareMin(ChoiceInfo choice) {
    final split = choice.split!;
    final extra = encrypting && choice.key == choiceKey ? scan!.bootBytes : 0;
    return math.min(split.min + extra, split.max);
  }

  /// The new system's share of a partition that is made smaller: the
  /// proposal until the user moves the slider.
  int share(ChoiceInfo choice) {
    final split = choice.split;
    if (split == null) return 0;
    final value = _shares[choice.key] ?? split.recommended;
    return value.clamp(shareMin(choice), split.max);
  }

  void setShare(ChoiceInfo choice, int bytes) {
    final split = choice.split;
    if (split == null) return;
    // Whole GB, the unit the window shows sizes in; the helper puts the
    // partitions on MiB boundaries.
    const gb = 1000000000;
    _shares[choice.key] = ((bytes / gb).round() * gb).clamp(shareMin(choice), split.max);
    notifyListeners();
  }

  void useRecommendedShare(ChoiceInfo choice) {
    _shares.remove(choice.key);
    notifyListeners();
  }

  // --- the new system's size ---

  String _sizeKey(ChoiceInfo choice) => '${diskPath ?? ''} ${choice.key}';

  /// How much of the disk or of its free space the new system takes (its own
  /// partitions together): all of it until the user moves the slider, 0 for a
  /// way of installing that offers no choice.
  int systemSize(ChoiceInfo choice) {
    final range = choice.size;
    if (range == null) return 0;
    return (_sizes[_sizeKey(choice)] ?? range.max).clamp(range.min, range.max);
  }

  /// Whether the new system takes all it can.
  bool takesAll(ChoiceInfo choice) => choice.size == null || systemSize(choice) >= choice.size!.max;

  /// The size the pictures of the disk draw: 0, all of it, unless less was
  /// picked (all of it is a little less than the disk: its partition table).
  int shownSize(ChoiceInfo choice) => takesAll(choice) ? 0 : systemSize(choice);

  void setSystemSize(ChoiceInfo choice, int bytes) {
    final range = choice.size;
    if (range == null) return;
    // Whole GB, the unit the window shows sizes in, except at the top: the
    // end of the slider is all of it, not the nearest whole GB below.
    const gb = 1000000000;
    final value = bytes >= range.max - gb ~/ 2 ? range.max : (bytes / gb).round() * gb;
    _sizes[_sizeKey(choice)] = value.clamp(range.min, range.max);
    notifyListeners();
  }

  void useAllSpace(ChoiceInfo choice) {
    _sizes.remove(_sizeKey(choice));
    notifyListeners();
  }

  /// The size for the request: only when less than all of it was picked, on
  /// a MiB boundary (where the helper puts partitions) and never below the
  /// smallest size.
  int? requestedSize(ChoiceInfo choice) {
    final range = choice.size;
    if (range == null || takesAll(choice)) return null;
    const mib = 1 << 20;
    var value = systemSize(choice) ~/ mib * mib;
    if (value < range.min) value = (range.min + mib - 1) ~/ mib * mib;
    return value >= range.max ? null : value;
  }

  // --- encryption ---

  /// Encryption is asked for and the chosen way of installing has room for it.
  bool get encrypting => encrypt && selectedChoice?.canEncrypt == true;

  /// What is wrong with the disk's password, by the helper's rules
  /// (system.check_passphrase): it is typed at every start, on the console,
  /// with the layout of the installed system.
  String? get passphraseProblem {
    if (passphrase.isEmpty) return 'passphrase-empty';
    if (passphrase.runes.any((c) => c < 32 || c == 127)) return 'passphrase-invalid';
    if (passphrase.runes.length < minPassphrase) return 'passphrase-short';
    if (needsLatinCompanion && passphrase.runes.any((c) => c > 127)) return 'passphrase-not-latin';
    return null;
  }

  bool get passphraseMatches => passphrase == passphraseRepeat;

  /// Whether the encrypted system can be opened by this computer's TPM: a
  /// TPM 2.0 and Secure Boot on, whose state the key is bound to
  /// (install.tpm_problems). An external disk too: it is then opened by the
  /// computer it was last opened on with the password.
  bool get tpmAvailable => hello?.tpm2 == true && hello?.secureBoot == true;

  bool get tpmUnlocking => encrypting && tpmUnlock && tpmAvailable;

  /// The way the system is encrypted, as the encryption page offers it: 'none',
  /// 'password' (asked for at every start) or 'tpm' (opened by the TPM, the
  /// password kept for when it does not).
  String get encryptionMode => !encrypt ? 'none' : (tpmUnlock && tpmAvailable ? 'tpm' : 'password');

  void setEncryptionMode(String mode) {
    encrypt = mode != 'none';
    tpmUnlock = mode == 'tpm';
    notifyListeners();
  }

  /// Automatic login on a system the TPM opens would give everything to
  /// whoever switches the computer on: it stays off (install.check refuses
  /// the two together as well).
  bool get autologinBlocked => tpmUnlocking;

  /// With the TPM the account's password is what keeps others out: it is
  /// held to the disk password's length (install.check does the same).
  int get minAccountPassword => tpmUnlocking ? minPassphrase : 0;

  void setEncrypt(bool on) {
    encrypt = on;
    notifyListeners();
  }

  void updatePassphrase({String? value, String? repeat}) {
    if (value != null) passphrase = value;
    if (repeat != null) passphraseRepeat = repeat;
    if (generated != null && passphrase != generated!.passphrase) generated = null;
    notifyListeners();
  }

  /// Whether a password for the disk can be made here (the helper says).
  bool get canGeneratePassphrase => hello?.passphraseGenerator == true;

  /// For whoever has no password in mind: the helper picks five words, and
  /// they become the disk's password, typed and repeated. What was in the
  /// fields before is replaced. A helper that cannot leaves them as they are.
  Future<void> generatePassphrase() async {
    if (generating) return;
    generating = true;
    generateFailed = false;
    notifyListeners();
    try {
      final made = await backend.generatePassphrase();
      if (!made.valid) throw BackendError('no-passphrase-generator');
      generated = made;
      passphrase = made.passphrase;
      passphraseRepeat = made.passphrase;
    } on BackendError {
      generateFailed = true;
    } finally {
      generating = false;
      notifyListeners();
    }
  }

  // --- account ---

  void updateAccount(void Function(Account a) change) {
    change(account);
    notifyListeners();
  }

  // --- summary ---

  List<ConfirmationInfo> get confirmations => selectedChoice?.confirmations ?? const [];

  void setTicked(String key, bool on) {
    if (on) {
      ticked.add(key);
    } else {
      ticked.remove(key);
    }
    notifyListeners();
    unawaited(refreshVerdict());
  }

  /// The disk side of the installation, as the helper's request.
  Json get request {
    final disk = selectedDisk;
    final choice = selectedChoice;
    if (disk == null || choice == null) return const {};
    final shrinking = choice.shrinkPartition != null && ticked.contains('backup');
    // The share of a partition that is made smaller, or less than all of a
    // disk or of its free space.
    final size = shrinking ? share(choice) : requestedSize(choice);
    return {
      'scenario': choice.scenario,
      'target_disk': disk.path,
      'confirmed_erase_of': ticked.contains('erase') ? disk.path : null,
      'confirmed_destroy_windows': ticked.contains('windows'),
      'recovery_key_confirmed': ticked.contains('recovery-key'),
      if (choice.rootPartition != null && ticked.contains('partition')) 'root_partition': choice.rootPartition,
      if (pickedExtras.isNotEmpty) 'extras': pickedExtras,
      if (encrypting) 'encrypt': true,
      if (tpmUnlocking) 'tpm_unlock': true,
      if (shrinking) 'shrink_partition': choice.shrinkPartition,
      'oboro_size': ?size,
      // The drive that was confirmed, not only its name.
      'target_identity': disk.identity,
    };
  }

  Json get settings => {
        'locale': locale,
        'layout': layout,
        'variant': variant,
        'timezone': timezone,
        'hostname': account.hostname,
        'fullname': account.fullname.trim(),
        'username': account.username,
        'autologin': account.autologin && !autologinBlocked,
      };

  Future<void> refreshVerdict() async {
    final asked = request;
    if (asked.isEmpty) return;
    checking = true;
    notifyListeners();
    try {
      final answer = await backend.check(asked);
      // Only the answer to what is ticked now counts; a slower answer to an
      // earlier state of the boxes is dropped.
      if (jsonEncode(asked) == jsonEncode(request)) verdict = answer;
    } catch (_) {
      verdict = const Verdict.pending();
    } finally {
      checking = false;
      notifyListeners();
    }
  }

  Future<void> refreshSettings() async {
    try {
      settingsProblems = await backend.checkSettings(settings, account.password,
          passphrase: encrypting ? passphrase : null);
    } catch (_) {
      settingsProblems = const ['settings-unchecked'];
    }
    notifyListeners();
  }

  bool get allTicked => confirmations.every((c) => ticked.contains(c.key));

  bool get canInstall =>
      verdict.allowed &&
      !checking &&
      allTicked &&
      settingsProblems.isEmpty &&
      account.problems(hello?.takenNames ?? const {}, minPassword: minAccountPassword).isEmpty;

  bool get erases => selectedChoice?.erasesDisk == true || selectedChoice?.rootPartition != null;

  // --- installation ---

  Future<void> startInstall() async {
    if (!canInstall || phase != Phase.wizard) return;
    phase = Phase.installing;
    installStarted = _clock();
    progress = null;
    notifyListeners();
    _events = backend.events.listen(_onEvent);
    try {
      await backend.install(request, settings, account.password, passphrase: encrypting ? passphrase : null);
    } on BackendError catch (error) {
      _onEvent(FinishedEvent.failure('prepare', '${error.code}: ${error.message}'));
    } finally {
      // The helper has the passwords now; the window does not keep them.
      account.forgetPassword();
      passphrase = '';
      passphraseRepeat = '';
      generated = null;
    }
  }

  void _onEvent(InstallEvent event) {
    switch (event) {
      case ProgressEvent():
        if (phase == Phase.installing) progress = event;
      case FinishedEvent():
        if (finished != null) return;
        finished = event;
        phase = event.ok ? Phase.finished : Phase.failed;
        if (!event.ok) unawaited(_loadLog());
    }
    notifyListeners();
  }

  Future<void> _loadLog() async {
    try {
      logLines = await backend.log();
      notifyListeners();
    } catch (_) {}
  }

  /// Seconds left, once there is enough progress to estimate it.
  int? get secondsLeft {
    final p = progress;
    final started = installStarted;
    if (p == null || started == null || p.fraction < 0.08 || p.fraction >= 1) return null;
    final elapsed = _clock().difference(started).inMilliseconds / 1000;
    return (elapsed / p.fraction * (1 - p.fraction)).round();
  }

  Future<void> powerOff() => backend.powerOff();

  @override
  void dispose() {
    _events?.cancel();
    super.dispose();
  }
}
