import 'package:intl/intl.dart';

import '../backend/model.dart';
import '../l10n/generated/app_localizations.dart';
import '../state/installer_state.dart';

/// Words for the codes and numbers the helper reports, in the window's
/// language.
extension Texts on AppLocalizations {
  /// Sizes as the desktop shows them: decimal units ("512 GB", "1,5 TB"),
  /// with the number in the language's own way of writing it.
  String size(int bytes) {
    final format = NumberFormat.decimalPatternDigits(locale: localeName, decimalDigits: 1);
    final whole = NumberFormat.decimalPattern(localeName);
    String number(double v) => v >= 100 || v == v.roundToDouble() ? whole.format(v.round()) : format.format(v);
    if (bytes < 1000) return sizeBytes(whole.format(bytes));
    if (bytes < 1000 * 1000) return sizeKB(number(bytes / 1000));
    if (bytes < 1000 * 1000 * 1000) return sizeMB(number(bytes / 1e6));
    if (bytes < 1000 * 1000 * 1000 * 1000) return sizeGB(number(bytes / 1e9));
    return sizeTB(number(bytes / 1e12));
  }

  String diskName(DiskInfo disk) =>
      diskLabel(disk.model.isEmpty ? diskUnnamed : ltr(disk.model), size(disk.size));

  String stepTitle(WizardStep step) => switch (step) {
        WizardStep.language => stepLanguage,
        WizardStep.keyboard => stepKeyboard,
        WizardStep.timezone => stepTimezone,
        WizardStep.disk => stepDisk,
        WizardStep.encryption => stepEncryption,
        WizardStep.software => stepSoftware,
        WizardStep.account => stepAccount,
        WizardStep.summary => stepSummary,
      };

  String phaseTitle(String step) => switch (step) {
        'prepare' => phasePrepare,
        'copy' => phaseCopy,
        'mount' => phaseMount,
        'configure' => phaseConfigure,
        'extras' => phaseExtras,
        'bootloader' => phaseBootloader,
        'verify' => phaseVerify,
        'finish' => phaseFinish,
        _ => phaseHelper,
      };

  String segmentName(Segment s) => switch (s.kind) {
        'free' => segFree,
        'new-esp' => segNewEsp,
        _ => switch (s.role) {
            'esp' => segEsp,
            'msr' => segMsr,
            'windows' => segWindows,
            'bitlocker' => segBitlocker,
            'recovery' => segRecovery,
            'linux' => segLinux,
            'swap' => segSwap,
            'data' => s.fstype.isEmpty ? segData : '$segData (${ltr(s.fstype)})',
            _ => segUnknown,
          },
      };

  /// What is on a partition that makes room: "Windows", "Linux", or the
  /// partition itself.
  String shrinkName(ChoiceInfo c) => switch (c.shrinkRole) {
        'windows' => 'Windows',
        'linux' => 'Linux',
        _ => ltr(c.shrinkPartition ?? ''),
      };

  /// Why a partition cannot make room now.
  String shrinkBlocked(String partition, String code, String distro) => switch (code) {
        'windows-hibernated' => shrinkHibernated(ltr(partition)),
        'ntfs-needs-check' => shrinkNeedsCheck(ltr(partition)),
        'no-room' => shrinkNoRoom(ltr(partition), distro),
        _ => shrinkUnreadable(ltr(partition)),
      };

  String choiceTitle(ChoiceInfo c, DiskInfo disk, String distro) {
    if (c.split != null) return choiceShrinkTitle(shrinkName(c));
    // Beside the ways that keep what is on an external disk, this one says
    // that it erases it.
    if (c.key == 'isolated') return disk.hasData ? choiceIsolatedEraseTitle : choiceIsolatedTitle;
    if (c.key == 'free-space') return choiceFreeSpaceTitle;
    if (c.rootPartition != null) return choiceReplaceTitle(ltr(c.rootPartition!));
    return disk.hasData ? choiceEraseTitle : choiceUseTitle;
  }

  String choiceDetail(ChoiceInfo c, DiskInfo disk, String distro) {
    if (c.split != null) return choiceShrinkDetail(shrinkName(c), distro);
    if (c.key == 'isolated') return choiceIsolatedDetail;
    final String detail;
    if (c.key == 'free-space') {
      detail = choiceFreeSpaceDetail(size(c.freeBytes ?? 0));
    } else if (c.rootPartition != null) {
      final contents = (c.partitionFstype ?? '').isEmpty ? choiceUnknownContents : ltr(c.partitionFstype!);
      detail = choiceReplaceDetail(contents, size(c.partitionSize ?? 0));
    } else {
      return disk.hasData ? choiceEraseDetail(distro) : choiceUseDetail;
    }
    // Next to what is on an external disk: nothing outside it changes, and
    // a disk without an EFI system partition gets one of its own.
    if (c.scenario != 'isolated-alongside') return detail;
    return [detail, choiceExternalKept, if (c.createsEsp) choiceExternalEsp].join(' ');
  }

  /// One short line about a disk for the list the user picks from.
  List<String> diskFacts(DiskInfo disk, int minDiskBytes) {
    final facts = <String>[disk.external ? diskExternal : diskInternal];
    if (disk.liveMedium) return [...facts, diskLiveMedium];
    if (disk.inUse) return [...facts, diskInUse];
    if (disk.readOnly) return [...facts, diskReadOnly];
    if (disk.tooSmall) return [...facts, diskTooSmall(size(minDiskBytes))];
    if (disk.hasBitlocker) {
      facts.add(diskBitlocker);
    } else if (disk.hasWindows) {
      facts.add(diskWindows);
    } else if (disk.hasData) {
      facts.add(diskData);
    } else {
      facts.add(diskEmpty);
    }
    // An external disk too: keeping what is on it needs GPT as well.
    if (disk.segments.any((s) => s.kind == 'partition') && disk.table != 'gpt') {
      facts.add(diskMbr);
    }
    if (disk.userMounted) facts.add(diskMounted);
    return facts;
  }

  String confirmation(ConfirmationInfo c, InstallerState state) {
    final disk = state.selectedDisk;
    return switch (c.key) {
      'erase' => confirmErase(disk == null ? '' : '${diskName(disk)}, ${ltr(disk.path)}'),
      'windows' => c.reason == 'boot-files' ? confirmWindowsBootFiles : confirmWindowsThisDisk,
      'partition' => confirmPartition(ltr(state.selectedChoice?.rootPartition ?? '')),
      'recovery-key' => confirmRecoveryKey,
      'backup' => confirmBackup(ltr(state.selectedChoice?.shrinkPartition ?? '')),
      _ => c.key,
    };
  }

  String untouched(UntouchedItem item, ScanResult scan) => switch (item.kind) {
        'disk' => untouchedDisk(
            scan.disk(item.disk) == null ? ltr(item.disk) : '${diskName(scan.disk(item.disk)!)}, ${ltr(item.disk)}'),
        'firmware' => untouchedFirmware,
        'partitions' => untouchedPartitions(item.partitions.map(ltr).join(listSeparator)),
        _ => item.kind,
      };

  String note(Note n, String distro) => switch (n.code) {
        'bitlocker-present' => noteBitlockerPresent,
        'bitlocker-no-chainload' => noteBitlockerNoChainload(distro),
        'bitlocker-key-unconfirmed' => noteBitlockerKeyUnconfirmed,
        'erase-not-confirmed' => noteEraseNotConfirmed,
        'windows-would-be-destroyed' => noteWindowsWouldBeDestroyed,
        'windows-boot-at-risk' => noteWindowsBootAtRisk,
        'target-mounted' => noteTargetMounted,
        'bios-dualboot-unsupported' => noteBiosDualboot,
        'target-changed' => noteTargetChanged,
        'target-too-small' => noteTargetTooSmall(distro),
        'table-not-gpt' => noteTableNotGpt,
        'external-needs-isolated' => noteExternalIsolated,
        'target-in-use' => noteTargetInUse,
        _ => noteOther(n.detail.isEmpty ? n.code : n.detail),
      };

  String extraTitle(ExtraInfo e) => switch (e.key) {
        'multimedia' => extraMultimediaTitle,
        'nvidia-current' => extraNvidiaCurrentTitle,
        'nvidia-580' => extraNvidia580Title,
        _ => e.title,
      };

  String extraBody(ExtraInfo e) => switch (e.key) {
        'multimedia' => extraMultimediaBody,
        'nvidia-current' => extraNvidiaCurrentBody,
        'nvidia-580' => extraNvidia580Body,
        _ => e.description,
      };

  String? driverText(DriverInfo? d) {
    if (d == null) return null;
    return switch (d.code) {
      'detected' => driverDetected(d.deviceName),
      'unsupported-card' => driverUnsupported(d.deviceName),
      'legacy-series' => driverLegacy(d.deviceName, d.series),
      'not-on-medium' => driverNotOnMedium(d.deviceName),
      _ => d.reason,
    };
  }

  String? accountError(String? code) => switch (code) {
        null => null,
        'username-empty' => errorUsernameEmpty,
        'username-invalid' => errorUsernameInvalid,
        'username-taken' => errorUsernameTaken,
        'hostname-invalid' => errorHostnameInvalid,
        'fullname-invalid' => errorFullnameInvalid,
        'password-empty' || 'password-invalid' => errorPasswordEmpty,
        'password-mismatch' => errorPasswordMismatch,
        'password-short' => errorPassphraseShort(InstallerState.minPassphrase),
        _ => code,
      };

  String? passphraseError(String? code) => switch (code) {
        null => null,
        'passphrase-empty' => errorPassphraseEmpty,
        'passphrase-short' => errorPassphraseShort(InstallerState.minPassphrase),
        'passphrase-not-latin' => errorPassphraseNotLatin,
        'passphrase-invalid' => errorPassphraseInvalid,
        'passphrase-mismatch' => errorPassphraseMismatch,
        _ => code,
      };

  /// A language's name inside a sentence: French, Spanish, Italian,
  /// Portuguese, Polish, Russian and Ukrainian write it in lower case there
  /// ("en japonais"), unlike in a list.
  String inSentence(String languageName) {
    const lower = {'fr', 'es', 'it', 'pt', 'pl', 'ru', 'uk'};
    if (!lower.contains(localeName.split('_').first) || languageName.isEmpty) return languageName;
    return languageName[0].toLowerCase() + languageName.substring(1);
  }

  /// An IBus engine as people know it, in the script of its own language
  /// where the window is shown in that language.
  String engineName(String engine) {
    final language = localeName.split('_').first;
    return switch (engine) {
      'anthy' => 'Anthy',
      'libpinyin' => language == 'zh' ? '拼音' : 'Pinyin',
      'libbopomofo' => language == 'zh' ? '注音' : 'Zhuyin',
      'hangul' => language == 'ko' ? '한글' : 'Hangul',
      _ => engine,
    };
  }

  String strengthName(int score) => [passwordWeak, passwordFair, passwordGood, passwordStrong][score.clamp(0, 3)];

  String timeLeft(int? seconds) {
    if (seconds == null) return estimating;
    if (seconds < 60) return lessThanAMinute;
    return minutesLeft((seconds / 60).round());
  }
}

/// A device path, zone name or file name inside a sentence: kept left to
/// right as one piece, also in Arabic ("/dev/nvme0n1", not "dev/nvme0n1/").
String ltr(String text) => '\u200E$text\u200E';

/// The page that a settings problem from the helper belongs to.
WizardStep stepOfProblem(String code) {
  if (code.startsWith('passphrase')) return WizardStep.encryption;
  if (code.startsWith('locale')) return WizardStep.language;
  if (code.startsWith('layout')) return WizardStep.keyboard;
  if (code.startsWith('timezone')) return WizardStep.timezone;
  return WizardStep.account;
}

/// Directionality-aware "current time in that zone", from its offset.
String zoneTime(Zone zone, String localeName, DateTime nowUtc) {
  final offset = zone.offsetMinutes;
  if (offset == null) return '';
  final local = nowUtc.add(Duration(minutes: offset));
  final time = DateFormat.Hm(localeName).format(DateTime.utc(local.year, local.month, local.day, local.hour, local.minute));
  final sign = offset < 0 ? '−' : '+';
  final h = (offset.abs() ~/ 60).toString().padLeft(2, '0');
  final m = (offset.abs() % 60).toString().padLeft(2, '0');
  return ltr('$time · UTC$sign$h:$m');
}
