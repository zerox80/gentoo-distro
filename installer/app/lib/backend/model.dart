// What the installer's helper reports, as Dart objects. Every field is read
// defensively: a value of the wrong type becomes an empty one instead of an
// exception in the middle of a page.

typedef Json = Map<String, Object?>;

String _s(Object? v) => v is String ? v : (v == null ? '' : '$v');
int _i(Object? v) => v is int ? v : (v is num ? v.toInt() : 0);
int? _iOrNull(Object? v) => v is int ? v : (v is num ? v.toInt() : null);
double _d(Object? v) => v is num ? v.toDouble() : 0;
bool _b(Object? v) => v == true;
List<Json> _list(Object? v) => v is List ? v.whereType<Map>().map((m) => m.cast<String, Object?>()).toList() : const [];
List<String> _strings(Object? v) => v is List ? v.map(_s).toList() : const [];
Json _map(Object? v) => v is Map ? v.cast<String, Object?>() : const {};

class Hello {
  Hello.fromJson(Json j)
      : alreadyRunning = _b(j['already_running']),
        distroName = _s(j['distro_name']).isEmpty ? 'Oboro OS' : _s(j['distro_name']),
        distroVersion = _s(j['distro_version']),
        firmware = _s(j['firmware']),
        secureBoot = _b(j['secure_boot']),
        tpm2 = _b(j['tpm2']),
        ramBytes = _i(j['ram_bytes']),
        takenNames = _strings(j['taken_names']).toSet(),
        passphraseGenerator = _b(j['passphrase_generator']),
        installing = _b(j['installing']);

  final bool alreadyRunning;
  final String distroName;
  final String distroVersion;
  final String firmware;

  /// Whether this computer runs with Secure Boot on. It stays on.
  final bool secureBoot;

  /// Whether a TPM 2.0 is there to open an encrypted system without its
  /// password.
  final bool tpm2;
  final int ramBytes;
  final Set<String> takenNames;

  /// Whether the helper can make a password for the disk (five words and
  /// their QR code): the live system has the word list for it.
  final bool passphraseGenerator;
  final bool installing;
}

/// A password the helper made for the disk: five words, each with a capital
/// first letter, hyphens between them and a digit after one of them; and its
/// QR code, one string of '1' (dark) and '0' per row.
class GeneratedPassphrase {
  GeneratedPassphrase.fromJson(Json j)
      : passphrase = _s(j['passphrase']),
        qr = _strings(j['qr']);

  final String passphrase;
  final List<String> qr;

  /// Words, and a code that is a square of dark and light.
  bool get valid =>
      passphrase.trim().isNotEmpty &&
      qr.length >= 21 &&
      qr.every((row) => row.length == qr.length && RegExp(r'^[01]+$').hasMatch(row));
}

class LanguageEntry {
  LanguageEntry.fromJson(Json j)
      : locale = _s(j['locale']),
        language = _s(j['language']),
        territory = _s(j['territory']),
        modifier = _s(j['modifier']),
        nativeLanguage = _s(j['native_language']),
        nativeCountry = _s(j['native_country']),
        languageName = _s(j['language_name']),
        countryName = _s(j['country_name']);

  final String locale;
  final String language;
  final String territory;
  final String modifier;
  final String nativeLanguage;
  final String nativeCountry;
  final String languageName;
  final String countryName;

  /// "Deutsch (Deutschland)", named in itself.
  String get nativeTitle => nativeCountry.isEmpty ? nativeLanguage : '$nativeLanguage ($nativeCountry)';

  /// "German (Germany)", in the language the installer is shown in.
  String get shownTitle => countryName.isEmpty ? languageName : '$languageName ($countryName)';
}

class KeyboardVariant {
  KeyboardVariant.fromJson(Json j)
      : variant = _s(j['variant']),
        name = _s(j['name']),
        english = _s(j['english']),
        latinCompanion = _b(j['latin_companion']);

  final String variant;
  final String name;
  final String english;
  final bool latinCompanion;
}

class KeyboardLayout {
  KeyboardLayout.fromJson(Json j)
      : layout = _s(j['layout']),
        name = _s(j['name']),
        english = _s(j['english']),
        latinCompanion = _b(j['latin_companion']),
        variants = _list(j['variants']).map(KeyboardVariant.fromJson).toList();

  final String layout;
  final String name;
  final String english;
  final bool latinCompanion;
  final List<KeyboardVariant> variants;

  KeyboardVariant? variantNamed(String v) {
    for (final variant in variants) {
      if (variant.variant == v) return variant;
    }
    return null;
  }
}

class Zone {
  Zone.fromJson(Json j)
      : zone = _s(j['zone']),
        country = _s(j['country']),
        countryName = _s(j['country_name']),
        city = _s(j['city']),
        comment = _s(j['comment']),
        offsetMinutes = _iOrNull(j['offset_minutes']);

  final String zone;
  final String country;
  final String countryName;
  final String city;
  final String comment;
  final int? offsetMinutes;
}

class LocaleDefaults {
  LocaleDefaults.fromJson(Json j)
      : layout = _s(j['layout']),
        variant = _s(j['variant']),
        timezone = _s(j['timezone']),
        inputMethod = j['input_method'] is String ? j['input_method'] as String : null;

  final String layout;
  final String variant;
  final String timezone;

  /// The IBus engine the installed system sets up for this language, if any.
  final String? inputMethod;
}

class Catalog {
  Catalog.fromJson(Json j)
      : languages = _list(j['languages']).map(LanguageEntry.fromJson).toList(),
        keyboards = _list(j['keyboards']).map(KeyboardLayout.fromJson).toList(),
        timezones = _list(j['timezones']).map(Zone.fromJson).toList(),
        defaults = _map(j['defaults']).map((k, v) => MapEntry(k, LocaleDefaults.fromJson(_map(v))));

  final List<LanguageEntry> languages;
  final List<KeyboardLayout> keyboards;
  final List<Zone> timezones;
  final Map<String, LocaleDefaults> defaults;

  LanguageEntry? language(String locale) {
    for (final l in languages) {
      if (l.locale == locale) return l;
    }
    return null;
  }

  KeyboardLayout? keyboard(String layout) {
    for (final k in keyboards) {
      if (k.layout == layout) return k;
    }
    return null;
  }

  Zone? zone(String name) {
    for (final z in timezones) {
      if (z.zone == name) return z;
    }
    return null;
  }
}

class Segment {
  Segment.fromJson(Json j)
      : kind = _s(j['kind']),
        path = _s(j['path']),
        start = _i(j['start']),
        size = _i(j['size']),
        fstype = _s(j['fstype']),
        label = _s(j['label']),
        role = _s(j['role']),
        mounted = _b(j['mounted']),
        kept = false;

  const Segment({
    required this.kind,
    this.path = '',
    this.start = 0,
    required this.size,
    this.fstype = '',
    this.label = '',
    this.role = '',
    this.mounted = false,
    this.kept = false,
  });

  /// "partition", "free", "filesystem", or in a preview "new" and "new-esp".
  final String kind;
  final String path;
  final int start;
  final int size;
  final String fstype;
  final String label;
  /// esp, msr, windows, bitlocker, recovery, linux, swap, data, unknown
  final String role;
  final bool mounted;
  /// In a preview: an existing partition that stays exactly as it is.
  final bool kept;

  Segment keptCopy() => Segment(
      kind: kind, path: path, start: start, size: size, fstype: fstype, label: label,
      role: role, mounted: mounted, kept: true);
}

/// How a partition's space can be shared with the new system, in bytes: the
/// new system gets between [min] and [max], [recommended] to begin with.
class SplitInfo {
  SplitInfo.fromJson(Json j)
      : size = _i(j['size']),
        keepMin = _i(j['keep_min']),
        min = _i(j['min']),
        max = _i(j['max']),
        recommended = _i(j['recommended']);

  final int size;
  final int keepMin;
  final int min;
  final int max;
  final int recommended;
}

/// How much of the disk, or of its free space, the new system may take, in
/// bytes: everything it makes (its own EFI system partition, the /boot of an
/// encrypted system, the root) between [min] and [max]. [max] is what it
/// takes when the user picks nothing; what it leaves stays unallocated.
class SizeRange {
  SizeRange.fromJson(Json j)
      : min = _i(j['min']),
        max = _i(j['max']);

  /// The range in a choice, or null where there is none or nothing to pick
  /// between.
  static SizeRange? offered(Object? v) {
    if (v is! Map) return null;
    final range = SizeRange.fromJson(_map(v));
    return range.min > 0 && range.max > range.min ? range : null;
  }

  final int min;
  final int max;
}

class ConfirmationInfo {
  ConfirmationInfo.fromJson(Json j)
      : key = _s(j['key']),
        reason = _s(j['reason']);

  final String key;
  final String reason;
}

class UntouchedItem {
  UntouchedItem.fromJson(Json j)
      : kind = _s(j['kind']),
        disk = _s(j['disk']),
        partitions = _strings(j['partitions']);

  final String kind;
  final String disk;
  final List<String> partitions;
}

class ChoiceInfo {
  ChoiceInfo.fromJson(Json j)
      : key = _s(j['key']),
        scenario = _s(j['scenario']),
        rootPartition = j['root_partition'] is String ? j['root_partition'] as String : null,
        erasesDisk = _b(j['erases_disk']),
        freeBytes = _iOrNull(j['free_bytes']),
        partitionSize = _iOrNull(j['partition_size']),
        partitionFstype = j['partition_fstype'] is String ? j['partition_fstype'] as String : null,
        createsEsp = _b(j['creates_esp']),
        // Older helpers did not say; every way of installing they offered had room.
        canEncrypt = j['can_encrypt'] != false,
        shrinkPartition = j['shrink_partition'] is String ? j['shrink_partition'] as String : null,
        shrinkRole = _s(j['shrink_role']),
        split = j['split'] is Map ? SplitInfo.fromJson(_map(j['split'])) : null,
        size = SizeRange.offered(j['size']),
        confirmations = _list(j['confirmations']).map(ConfirmationInfo.fromJson).toList(),
        untouched = _list(j['untouched']).map(UntouchedItem.fromJson).toList();

  final String key;
  final String scenario;
  final String? rootPartition;
  final bool erasesDisk;
  final int? freeBytes;
  final int? partitionSize;
  final String? partitionFstype;
  final bool createsEsp;

  /// Room for an encrypted system: a /boot of its own beside the root.
  final bool canEncrypt;

  /// Making room: the partition that is made smaller, what is on it
  /// ("windows", "linux", "data"), and how its space can be shared.
  final String? shrinkPartition;
  final String shrinkRole;
  final SplitInfo? split;

  /// Erasing a disk or using free space: how much of it the new system may
  /// take. Null where it takes what it is given (a partition it replaces,
  /// the share of one that is made smaller).
  final SizeRange? size;
  final List<ConfirmationInfo> confirmations;
  final List<UntouchedItem> untouched;

  /// Nothing outside the chosen disk is written: no firmware boot entry, the
  /// disk starts from the firmware's boot menu (an external disk).
  bool get isolated => scenario == 'isolated' || scenario == 'isolated-alongside';

  /// Every partition that is not given up stays as it is.
  bool get keepsPartitions => scenario == 'alongside' || scenario == 'isolated-alongside';
}

class DiskInfo {
  DiskInfo.fromJson(Json j)
      : path = _s(j['path']),
        model = _s(j['model']),
        size = _i(j['size']),
        identity = _s(j['identity']),
        external = _b(j['external']),
        transport = _s(j['transport']),
        table = _s(j['table']),
        selectable = _b(j['selectable']),
        inUse = _b(j['in_use']),
        inUseReason = _s(j['in_use_reason']),
        liveMedium = _b(j['live_medium']),
        tooSmall = _b(j['too_small']),
        readOnly = _b(j['read_only']),
        hasWindows = _b(j['has_windows']),
        hasBitlocker = _b(j['has_bitlocker']),
        hasData = _b(j['has_data']),
        userMounted = _b(j['user_mounted']),
        freeBytes = _i(j['free_bytes']),
        segments = _list(j['segments']).map(Segment.fromJson).toList(),
        choices = _list(j['choices']).map(ChoiceInfo.fromJson).toList(),
        recommended = j['recommended'] is String ? j['recommended'] as String : null,
        shrinkBlocked = _list(j['shrink_blocked']).map((b) => (_s(b['partition']), _s(b['code']))).toList();

  final String path;
  final String model;
  final int size;
  final String identity;
  final bool external;
  final String transport;
  final String table;
  final bool selectable;
  final bool inUse;
  final String inUseReason;
  final bool liveMedium;
  final bool tooSmall;
  final bool readOnly;
  final bool hasWindows;
  final bool hasBitlocker;
  final bool hasData;
  final bool userMounted;
  final int freeBytes;

  /// The way of installing the window marks as recommended, if any.
  final String? recommended;

  /// Partitions that could have made room and cannot now: (path, reason).
  final List<(String, String)> shrinkBlocked;
  final List<Segment> segments;
  final List<ChoiceInfo> choices;

  ChoiceInfo? choice(String key) {
    for (final c in choices) {
      if (c.key == key) return c;
    }
    return null;
  }
}

class ExtraInfo {
  ExtraInfo.fromJson(Json j)
      : key = _s(j['key']),
        title = _s(j['title']),
        description = _s(j['description']),
        preselected = _b(j['preselected']);

  final String key;
  final String title;
  final String description;
  final bool preselected;
}

class DriverInfo {
  DriverInfo.fromJson(Json j)
      : component = j['component'] is String ? j['component'] as String : null,
        deviceName = _s(j['device_name']),
        code = _s(j['code']),
        series = _s(j['series']),
        reason = _s(j['reason']);

  final String? component;
  final String deviceName;
  final String code;
  final String series;
  final String reason;
}

class ScanResult {
  ScanResult.fromJson(Json j)
      : firmware = _s(j['firmware']),
        disks = _list(j['disks']).map(DiskInfo.fromJson).toList(),
        hasWindows = _b(j['has_windows']),
        hasBitlocker = _b(j['has_bitlocker']),
        extras = _list(_map(j['extras'])['offered']).map(ExtraInfo.fromJson).toList(),
        driver = _map(j['extras'])['driver'] is Map ? DriverInfo.fromJson(_map(_map(j['extras'])['driver'])) : null,
        minDiskBytes = _i(j['min_disk_bytes']),
        minRootBytes = _i(j['min_root_bytes']),
        espBytes = _i(j['esp_bytes']),
        bootBytes = _i(j['boot_bytes']) > 0 ? _i(j['boot_bytes']) : 2 << 30;

  final String firmware;
  final List<DiskInfo> disks;
  final bool hasWindows;
  final bool hasBitlocker;
  final List<ExtraInfo> extras;
  final DriverInfo? driver;
  final int minDiskBytes;
  final int minRootBytes;
  final int espBytes;

  /// The /boot of an encrypted system.
  final int bootBytes;

  DiskInfo? disk(String path) {
    for (final d in disks) {
      if (d.path == path) return d;
    }
    return null;
  }
}

class Note {
  Note.fromJson(Json j)
      : code = _s(j['code']),
        detail = _s(j['detail']);

  final String code;
  final String detail;
}

class Verdict {
  Verdict.fromJson(Json j)
      : allowed = _b(j['allowed']),
        blockers = _list(j['blockers']).map(Note.fromJson).toList(),
        warnings = _list(j['warnings']).map(Note.fromJson).toList();

  const Verdict.pending()
      : allowed = false,
        blockers = const [],
        warnings = const [];

  final bool allowed;
  final List<Note> blockers;
  final List<Note> warnings;
}

sealed class InstallEvent {}

class ProgressEvent extends InstallEvent {
  ProgressEvent.fromJson(Json j)
      : step = _s(j['step']),
        detail = _s(j['detail']),
        stepFraction = _d(j['step_fraction']),
        fraction = _d(j['fraction']),
        steps = _strings(j['steps']),
        elapsed = _d(j['elapsed']);

  final String step;
  final String detail;
  final double stepFraction;
  final double fraction;
  final List<String> steps;
  final double elapsed;
}

class FinishedEvent extends InstallEvent {
  FinishedEvent.fromJson(Json j)
      : ok = _b(j['ok']),
        step = _s(j['step']),
        message = _s(j['message']),
        log = _s(j['log']),
        backupDir = _s(j['backup_dir']),
        secureBoot = j['secure_boot'] is Map ? SecureBootResult.fromJson(_map(j['secure_boot'])) : null;

  FinishedEvent.failure(this.step, this.message)
      : ok = false,
        log = '',
        backupDir = '',
        secureBoot = null;

  final bool ok;
  final String step;
  final String message;
  final String log;
  final String backupDir;

  /// What the first start asks for, on UEFI; null on BIOS.
  final SecureBootResult? secureBoot;
}

/// The key of the installed system and shim's list of keys (MOK). With
/// Secure Boot on, the person at the computer enrols the key once, at the
/// first start, in shim's MokManager.
class SecureBootResult {
  SecureBootResult.fromJson(Json j)
      : enabled = _b(j['enabled']),
        enrolment = _s(j['enrolment']),
        code = _s(j['code']),
        keyFile = _s(j['key_file']).isEmpty ? 'ENROLL_THIS_KEY_IN_MOKMANAGER.cer' : _s(j['key_file']),
        volume = _s(j['volume']);

  final bool enabled;

  /// "queued": MokManager asks at the next start, and wants [code].
  /// "from-disk": the key is enrolled from the ESP after "Verification failed".
  /// "none": nothing to do (Secure Boot is off).
  final String enrolment;

  /// The one-time code MokManager asks for; empty unless queued.
  final String code;

  /// Where "Enroll key from disk" finds the key on the ESP.
  final String keyFile;

  /// The label of that ESP, which MokManager lists it by (OBORO_EXT on an
  /// external disk); empty when it has none.
  final String volume;

  bool get queued => enrolment == 'queued' && code.isNotEmpty;
  bool get fromDisk => enrolment == 'from-disk';
}
